"""Reuse the journaled Responses client without changing earlier sealed trials."""

from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location

from harness_lab.matrix import meter


OUTPUT = 6144
TIMEOUT = 180
LIMIT = 35_000_000_000
PRIOR = 9_352_991_725
SETTINGS = dict(meter.SETTINGS, max_output_tokens=OUTPUT, text={"format": {"type": "json_object"}})


def _decode(model, reply, entry):
    """Meter incomplete replies too. No commentary, reasoning text or provider IDs."""
    if (reply.get("model") != meter.MODELS[model] or reply.get("service_tier") != "default"
            or reply.get("reasoning", {}).get("effort") != "low"):
        entry["status"] = "settings_mismatch"
        return None
    entry.update(client.account(model, reply["usage"]))
    if reply["status"] != "completed":
        entry["status"] = "incomplete"
        return None
    messages = [m for m in reply["output"] if m["type"] == "message"
                and m.get("phase") in (None, "final_answer")]
    if len(messages) == 1:
        parts = messages[0]["content"]
        if parts and all(p["type"] == "output_text" for p in parts):
            entry["status"] = "returned"
            return "".join(p["text"] for p in parts)
    entry["status"] = "invalid_text"
    return None


def reserve(model, inputs=meter.CONTEXT, outputs=OUTPUT):
    return meter.bound(model, inputs, outputs)


def _connection(host, *, timeout):
    if host != "api.openai.com" or timeout != 45:
        raise ValueError("Unexpected upstream settings")
    return meter.HTTPSConnection(host, timeout=TIMEOUT)


def _private_client():
    spec = spec_from_file_location("_click_meter", meter.__file__)
    local = module_from_spec(spec)
    spec.loader.exec_module(local)
    local.OUTPUT = OUTPUT
    local.SETTINGS = SETTINGS
    local.bound = reserve
    local.decode = _decode
    local.HTTPSConnection = _connection
    return local


client = _private_client()


def charges(entries):
    totals = Counter()
    for entry in entries:
        if "cost_nanos" in entry:
            usage = dict(input_tokens=entry["input_tokens"], output_tokens=entry["output_tokens"],
                         input_tokens_details={k: entry[k] for k in ("cached_tokens", "cache_write_tokens")},
                         output_tokens_details={"reasoning_tokens": entry["reasoning_tokens"]})
            usage = client.account(entry["model"], usage)
            if any(entry[k] != v for k, v in usage.items()):
                raise ValueError("Invalid metering")
            totals.update(usage)
        elif entry["bound_nanos"] == reserve(entry["model"]) and entry["status"] != "returned":
            totals["unknown"] += 1
            totals["bound_nanos"] += entry["bound_nanos"]
        else:
            raise ValueError("Missing usage must keep full reserve")
    fields = ("input_tokens", "output_tokens", "cached_tokens", "cache_write_tokens",
              "reasoning_tokens", "bound_nanos")
    return dict(calls=len(entries), statuses=dict(Counter(e["status"] for e in entries)),
                **{field: totals[field] for field in fields}, unknown_calls=totals["unknown"],
                metered_nanos=totals["cost_nanos"],
                cost_nanos=None if totals["unknown"] else totals["cost_nanos"])


def audit(journal, events, prior=0):
    """Reconstruct outstanding reservations in their physical order, including overlaps."""
    pending, bills = {}, {}
    total = prior
    for item in journal:
        number, model = item["number"], item["model"]
        if "reserve" in item:
            if number != 1 + len(bills) + len(pending) or item["reserve"] != reserve(model):
                raise ValueError("Bad reservation")
            pending[number] = model
            total += reserve(model)
            if total > LIMIT:
                raise ValueError("Concurrent exposure over budget")
        else:
            if model != pending.pop(number, None):
                raise ValueError("Bad settlement")
            total += item["bound_nanos"] - reserve(model)
            bills[number] = item
    ordered = [event["bill"] for event in events]
    if pending or ordered != [bills[n] for n in sorted(bills)]:
        raise ValueError("Journal and attempts differ")
    if total != prior + charges(ordered)["bound_nanos"]:
        raise ValueError("Wrong final exposure")
    return total
