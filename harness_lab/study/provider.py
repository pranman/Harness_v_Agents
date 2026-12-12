"""Opt-in OpenAI Responses transport. All accounting uses integer nanodollars."""

from http.client import HTTPSConnection
import json
import os
import re


MODEL = "gpt-6-luna"
CONTEXT = 1_050_000
OUTPUT = 1024
# 2026-12-11 standard text pricing, developers.openai.com/api/docs/models/gpt-6-luna
# Reserve the full context at cache-write rates, long-context multipliers
# and the regional uplift, including the output allowance a second time.
INPUT_RATE = 275    # $0.125/M * 2 * 1.10
OUTPUT_RATE = 825   # $0.50/M * 1.5 * 1.10
RESERVE = CONTEXT * INPUT_RATE + OUTPUT * OUTPUT_RATE
USD = 10**9
SETTINGS = dict(model=MODEL, store=False, service_tier="default", tools=[],
                reasoning={"effort": "none"}, max_output_tokens=OUTPUT,
                text={"format": {"type": "json_object"}})


def _request(payload):
    # A single direct HTTPS request. No redirects or implicit transport retries.
    connection = HTTPSConnection("api.openai.com", timeout=30)
    try:
        connection.request("POST", "/v1/responses", body=json.dumps(payload).encode(),
                           headers={"Content-Type": "application/json",
                                    "Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]})
        response = connection.getresponse()
        if response.status != 200:
            raise ValueError("Provider rejected request")
        return json.loads(response.read(65_537))
    finally:
        connection.close()


def budget_nanos(amount):
    if not isinstance(amount, str) or not re.fullmatch(r"[0-9]{1,6}(?:\.[0-9]{1,9})?", amount):
        raise ValueError("Supply a positive USD budget with up to nine decimal places")
    whole, _, fraction = amount.partition(".")
    value = int(whole) * USD + int(fraction.ljust(9, "0"))
    if value <= 0:
        raise ValueError("The USD budget must be positive")
    return value


def usage_bound(inputs, outputs):
    if (type(inputs) is not int or type(outputs) is not int
            or not 1 <= inputs <= CONTEXT or not 0 <= outputs <= OUTPUT):
        raise ValueError("Invalid metering data")
    return inputs * INPUT_RATE + outputs * OUTPUT_RATE


class OpenAI:
    """One sequential study owns one ledger, shared by every build and ticket."""

    def __init__(self, *, opt_in, budget, transport=None):
        if opt_in is not True:
            raise ValueError("Live inference requires explicit opt-in")
        self.budget = budget_nanos(budget)
        if self.budget < RESERVE:
            raise ValueError(f"Budget below the per-request reserve of USD {RESERVE / USD:.9f}")
        if transport is None and not os.environ.get("OPENAI_API_KEY"):
            raise ValueError("Set OPENAI_API_KEY in the controller environment")
        self.transport = transport or _request
        self.spent_bound = 0
        self.stop_reason = None

    def ask(self, arm, phase, prompt):
        if not ((arm in ("A", "B") and phase == "ticket")
                or (arm == "C" and phase == "build")):
            raise PermissionError("No inference capability for this operation")
        if self.stop_reason is not None or self.spent_bound + RESERVE > self.budget:
            self.stop_reason = self.stop_reason or "budget_stop"
            return None, dict(status=self.stop_reason, calls=0, bound_nanos=0)
        self.spent_bound += RESERVE
        entry = dict(status="provider_error", calls=1, bound_nanos=RESERVE)
        try:
            response = self.transport(dict(SETTINGS, input=prompt))
            if response["model"] != MODEL or response["service_tier"] != "default":
                self.stop_reason = "provider_stop"
                return None, dict(entry, status="settings_mismatch")
            usage = response["usage"]
            inputs, outputs = usage["input_tokens"], usage["output_tokens"]
            bound = usage_bound(inputs, outputs)
            self.spent_bound -= RESERVE - bound
            entry.update(input_tokens=inputs, output_tokens=outputs, bound_nanos=bound)
            if response["status"] != "completed":
                entry["status"] = "incomplete"
                return None, entry
            texts = [part["text"] for item in response["output"] if item["type"] == "message"
                     for part in item["content"] if part["type"] == "output_text"]
            if len(texts) == 1 and isinstance(texts[0], str):
                return texts[0], dict(entry, status="returned")
        except TimeoutError:
            entry["status"] = "timeout"
        except Exception:
            # Never copy provider bodies, keys, exception text or headers to evidence.
            pass
        return None, entry
