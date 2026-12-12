"""Bound and journal every attempt before contacting the Responses API."""

from collections import Counter
from http.client import HTTPSConnection
import json
import logging
import os
from pathlib import Path
from threading import Lock
from time import monotonic, sleep

from harness_lab.study.provider import budget_nanos

ROOT = Path(__file__).resolve().parents[2]
PRIVATE = ROOT / ".study-local" / "matrix"
MODELS = {"Luna": "gpt-6-luna", "Terra": "gpt-6.1-terra", "Sol": "gpt-6.2-sol"}
# Standard text prices on 2026-12-12 in nanodollars/token. Default cache TTL.
# https://developers.openai.com/api/docs/pricing
RATES = {
    "Luna": dict(ordinary=100, read=10, write=125, output=500),
    "Terra": dict(ordinary=1000, read=50, write=1250, output=5000),
    "Sol": dict(ordinary=2000, read=100, write=2500, output=10000),
}
CONTEXT = 1_050_000
OUTPUT = 1024
LIMIT = 75 * 10**9
SETTINGS = dict(service_tier="default", store=False, tools=[], reasoning={"effort": "low"},
                max_output_tokens=OUTPUT)


def bound(model, inputs=CONTEXT, outputs=OUTPUT):
    """All input as 30-minute writes, long context and regional premiums."""
    rates = RATES[model]
    return (inputs * rates["write"] * 220 + outputs * rates["output"] * 165) // 100


def account(model, usage):
    inputs, outputs = usage["input_tokens"], usage["output_tokens"]
    details = usage["input_tokens_details"]
    read, write = details["cached_tokens"], details["cache_write_tokens"]
    reasoning = usage["output_tokens_details"]["reasoning_tokens"]
    if (not all(type(v) is int and v >= 0 for v in (inputs, outputs, read, write, reasoning))
            or not 0 < inputs <= CONTEXT or read + write > inputs
            or not reasoning <= outputs <= OUTPUT):
        raise ValueError("Invalid metering")
    rates = RATES[model]
    # A long prompt would be unexpected. Price the entire request accordingly.
    charge = ((inputs - read - write) * rates["ordinary"]
              + read * rates["read"] + write * rates["write"])
    output = outputs * rates["output"]
    cost = charge + output if inputs <= 272_000 else 2 * charge + output * 3 // 2
    return dict(input_tokens=inputs, output_tokens=outputs, cached_tokens=read,
                cache_write_tokens=write, reasoning_tokens=reasoning, cost_nanos=cost,
                bound_nanos=bound(model, inputs, outputs))


def client():
    """Read one local credential only on explicit live runs. Never log provider data."""
    from dotenv import dotenv_values

    previous = logging.root.manager.disable
    logging.disable(logging.CRITICAL)
    try:
        values = dotenv_values(ROOT / ".env", interpolate=False)
        key = values.get("OPENAI_API_KEY") or values.get("openai-api-key")
    finally:
        logging.disable(previous)
    if not key:
        raise ValueError("No controller credential")

    def post(payload):
        connection = HTTPSConnection("api.openai.com", timeout=45)
        try:
            connection.request("POST", "/v1/responses", body=json.dumps(payload).encode(),
                               headers={"Content-Type": "application/json",
                                        "Authorization": "Bearer " + key})
            response = connection.getresponse()
            if response.status != 200:
                return response.status, None
            return 200, json.loads(response.read(131_073))
        finally:
            connection.close()

    return post


def decode(model, reply, entry):
    if (reply.get("model") != MODELS[model] or reply.get("service_tier") != "default"
            or reply.get("reasoning", {}).get("effort") != "low"):
        entry["status"] = "settings_mismatch"
        return None
    entry.update(account(model, reply["usage"]))
    if reply["status"] != "completed":
        entry["status"] = "incomplete"
        return None
    # Only final text, never commentary or hidden reasoning. A message can
    # have multiple fragments. Reject ambiguous sets of final messages.
    messages = [item for item in reply["output"] if item["type"] == "message"
                and item.get("phase") in (None, "final_answer")]
    if len(messages) == 1:
        parts = messages[0]["content"]
        if parts and all(p["type"] == "output_text" for p in parts):
            answer = "".join(p["text"] for p in parts).strip()
            if answer and len(answer) <= 1024:
                entry["status"] = "returned"
                return answer
    entry["status"] = "invalid_text"
    return None


class Ledger:
    """An exclusive, append-only journal. One process, all worker threads."""

    def __init__(self, file, *, allow_paid, budget, prior=0, transport=None):
        if allow_paid is not True:
            raise ValueError("Live calls require explicit opt-in")
        self.budget = budget_nanos(budget)
        if not 0 <= prior < self.budget <= LIMIT:
            raise ValueError("Budget unavailable")
        self.bound = prior
        self.stop = None
        self.post = transport or client()
        self.file = file
        self.lock = Lock()
        self.counts = Counter()
        self.next_start = 0

    def log(self, record):
        print(json.dumps(record, separators=(",", ":")), file=self.file, flush=True)
        os.fsync(self.file.fileno())

    def ask(self, model, prompt):
        reserve = bound(model)
        # Stagger starts without holding the accounting lock during I/O.
        while True:
            with self.lock:
                if self.stop:
                    return None, None
                wait = self.next_start - monotonic()
                if wait <= 0:
                    if self.bound + reserve > self.budget:
                        self.stop = "budget_stop"
                        return None, None
                    self.bound += reserve
                    number = self.counts.total() + 1
                    self.counts["pending"] += 1
                    self.log(dict(number=number, model=model, reserve=reserve))
                    self.next_start = monotonic() + .08
                    break
            sleep(wait)
        entry = dict(number=number, model=model, status="provider_error", bound_nanos=reserve)
        answer = None
        try:
            status, reply = self.post(dict(SETTINGS, model=MODELS[model], input=prompt))
            if status == 200:
                answer = decode(model, reply, entry)
            else:
                entry["status"] = f"http_{status}"
        except TimeoutError:
            entry["status"] = "timeout"
        except Exception:
            # A failed transport can still be billable. Never log response
            # bodies, exception details, request headers or the credential.
            pass
        with self.lock:
            self.log(entry)
            self.bound -= reserve - entry["bound_nanos"]
            self.counts["pending"] -= 1
            self.counts[entry["status"]] += 1
            if entry["status"] in ("settings_mismatch", "http_400", "http_401", "http_403", "http_404"):
                self.stop = entry["status"]
            if entry["status"] == "http_429":
                self.next_start = max(self.next_start, monotonic() + 30)
            if number % 100 == 0:
                print("Requests started", number, "statuses", dict(self.counts), flush=True)
        return answer, entry
