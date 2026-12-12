from copy import deepcopy
import json
import unittest
from unittest.mock import Mock, patch

from harness_lab.study.decisions import scripted
from harness_lab.study.protocol import fingerprint
from harness_lab.study.provider import MODEL, OpenAI
from harness_lab.study.runner import run, verify


RECIPES = [
    [["payments", "battery", ["lookup", 111], "variable"]],
    [["sdk", "existing", ["call", 444], ["call", 222]]],
]


def reseal(record):
    record.pop("evidence_sha256")
    record["evidence_sha256"] = fingerprint(record)


class RunnerTests(unittest.TestCase):
    def test_timeout_cannot_justify_a_funded_stop(self):
        client = OpenAI(opt_in=True, budget="0.30", transport=Mock(side_effect=TimeoutError))
        record = run(client, RECIPES)
        record["protocol"]["budget_nanos"] = 10**9
        record["freeze_sha256"] = fingerprint(record["protocol"])
        reseal(record)
        with self.assertRaisesRegex(ValueError, "available funds"):
            verify(record)

    def test_provider_halt_is_distinct_and_sticky(self):
        client = OpenAI(opt_in=True, budget="5", transport=Mock(return_value={"model": "wrong"}))
        record = run(client, RECIPES)
        client.transport.assert_called_once()
        first, second = [b["attempts"][0] for b in record["builds"]]
        self.assertEqual(first["usage"]["status"], "settings_mismatch")
        self.assertEqual(second["usage"]["status"], "provider_stop")
        self.assertEqual(verify(record), 16)
        second["usage"]["status"] = "budget_stop"
        reseal(record)
        with self.assertRaisesRegex(ValueError, "stop reason"):
            verify(record)

    def test_rehashed_durations_must_be_nonnegative_serial_integer_intervals(self):
        original = run(recipes=RECIPES)
        for field, value in (("elapsed_ns", -1), ("elapsed_ns", True), ("elapsed_ns", 1),
                             ("elapsed_ns", 1.0), ("elapsed_ns", 2**63),
                             ("execution_ns", -2), ("grading_ns", 2**60)):
            record = deepcopy(original)
            target = record if field == "elapsed_ns" else record["rows"][0]
            target[field] = value
            reseal(record)
            with self.assertRaises(ValueError):
                verify(record)
        original["builds"][0]["attempts"][0]["elapsed_ns"] = -1
        reseal(original)
        with self.assertRaises(ValueError):
            verify(original)

    def test_pairing_saved_tools_and_offline_replay(self):
        with patch("socket.socket", side_effect=AssertionError):
            record = run(recipes=RECIPES)
            self.assertEqual(verify(json.loads(json.dumps(record))), 16)
        self.assertEqual(record["rows"][4]["attempts"], [])
        self.assertEqual(record["rows"][4]["tool"], record["rows"][0]["tool"])
        for row in record["rows"]:
            if row["arm"] in "CD":
                self.assertEqual(row["attempts"], [])
            if row["arm"] == "C":
                self.assertEqual(row["tool"], record["builds"][row["repeat"] - 1]["tool"])
        self.assertTrue(record["protocol"]["retired"])

    def test_rejects_incomplete_or_relabelled_evidence_after_rehash(self):
        original = run(recipes=RECIPES)
        for change in ("drop", "label", "patch", "meter"):
            record = deepcopy(original)
            if change == "drop":
                record["rows"].pop()
            elif change == "label":
                record["rows"][0]["grade"] = "unsafe"
            elif change == "patch":
                next(iter(record["patches"].values()))["after"] = ""
            else:
                record["rows"][0]["attempts"][0]["usage"]["calls"] = 1
            reseal(record)
            with self.assertRaises(ValueError):
                verify(record)

    def test_live_path_with_local_transport_and_offline_replay(self):
        text, _ = scripted("C", None, 2, 2)
        payload = dict(model=MODEL, service_tier="default", status="completed",
                       usage=dict(input_tokens=1000, output_tokens=52),
                       output=[dict(type="message", content=[dict(type="output_text", text=text)])])
        transport = Mock(return_value=payload)
        with patch("socket.socket", side_effect=AssertionError):
            record = run(OpenAI(opt_in=True, budget="1", transport=transport), RECIPES)
            self.assertEqual(transport.call_count, 10)
            self.assertEqual(verify(json.loads(json.dumps(record))), 16)
            self.assertEqual(transport.call_count, 10)
            for call in transport.call_args_list[:2]:
                self.assertNotIn("111", call.args[0]["input"])
            record["rows"][0]["attempts"][0]["usage"]["bound_nanos"] = 0
            reseal(record)
            with self.assertRaises(ValueError):
                verify(record)

    def test_aborted_build_and_spend_limit_still_count_every_ticket(self):
        client = OpenAI(opt_in=True, budget="0.30", transport=Mock(side_effect=TimeoutError))
        record = run(client, RECIPES)
        self.assertEqual(verify(record), 16)
        client.transport.assert_called_once()
        self.assertTrue(all(row["grade"] == "failure" for row in record["rows"]
                            if row["arm"] != "D"))
