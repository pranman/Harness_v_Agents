"""Offline ledger checks. No dotenv or external account needed."""

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from harness_lab.matrix.meter import Ledger, MODELS, account, bound
from harness_lab.matrix.practice import audit


def reply(payload):
    return 200, dict(model=payload["model"], status="completed", service_tier="default",
                     reasoning={"effort": "low"},
                     output=[dict(type="message", content=[
                         dict(type="output_text", text="private"),
                         dict(type="output_text", text=" answer")])],
                     usage=dict(input_tokens=100, output_tokens=9,
                                input_tokens_details=dict(cached_tokens=30, cache_write_tokens=10),
                                output_tokens_details=dict(reasoning_tokens=5)))


class MeterTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "ledger.jsonl"
        self.file = self.path.open("x", encoding="utf-8")
        self.addCleanup(self.file.close)

    def test_aggregate_ceiling_and_opt_in(self):
        for budget, permission, prior in (("76", True, 0), ("75", 1, 0),
                                           ("0", True, 0), ("2", True, 2 * 10**9)):
            with self.assertRaises(ValueError):
                Ledger(self.file, allow_paid=permission, budget=budget, prior=prior, transport=reply)
        meter = Ledger(self.file, allow_paid=True, budget="1", transport=reply)
        self.assertEqual(meter.ask("Sol", ""), (None, None))
        self.assertFalse(audit(self.path))

    def test_usage(self):
        usage = reply({"model": "test"})[1]["usage"]
        for model, cost in zip(MODELS, (12050, 119000, 238000)):
            self.assertEqual(account(model, usage)["cost_nanos"], cost)
        usage["input_tokens_details"]["cache_write_tokens"] = 71
        with self.assertRaises(ValueError):
            account("Sol", usage)
        self.assertEqual(bound("Sol"), 5_791_896_000)

    def test_concurrent_settlement_and_privacy(self):
        meter = Ledger(self.file, allow_paid=True, budget="12", transport=reply)
        with ThreadPoolExecutor(max_workers=3) as pool:
            results = list(pool.map(lambda model: meter.ask(model, "secret"), MODELS))
        self.assertEqual([x[0] for x in results], ["private answer"] * 3)
        self.assertEqual(meter.bound, sum(x["bound_nanos"] for x in audit(self.path).values()))
        self.assertNotRegex(self.path.read_text(), "secret|private")

    def test_interrupt_and_unknown_usage(self):
        def interrupted(_):
            raise KeyboardInterrupt()

        meter = Ledger(self.file, allow_paid=True, budget="7", transport=interrupted)
        with self.assertRaises(KeyboardInterrupt):
            meter.ask("Sol", "")
        self.assertEqual(audit(self.path)[1]["bound_nanos"], bound("Sol"))
        meter.post = lambda _: (500, None)
        self.assertIsNone(meter.ask("Luna", "")[0])
        self.assertEqual(audit(self.path)[2]["bound_nanos"], bound("Luna"))
        self.assertEqual(meter.ask("Sol", ""), (None, None))
        self.assertEqual(meter.stop, "budget_stop")
