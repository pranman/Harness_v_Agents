"""Offline controls for the fresh sample. No credentials, provider or live journal."""

from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from itertools import count
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from harness_lab.matrix import meter
from repair_lab import compat, trial
from repeat_lab import __main__ as repeat


class RepeatTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first = repeat.previous()
        cls.old = cls.first["frozen"]

    def test_same_client_and_request_except_for_timeout(self):
        fake = Mock(return_value={"OPENAI_API_KEY": "fixture"})
        payload = dict(meter.SETTINGS, model=meter.MODELS["Luna"], input="test")
        with (patch.dict("sys.modules", {"dotenv": SimpleNamespace(dotenv_values=fake)}),
              patch.object(meter, "HTTPSConnection") as connection):
            response = connection.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = b"{}"
            for factory, timeout in ((repeat.transport, 120), (meter.client, 45)):
                connection.reset_mock()
                fake.reset_mock()
                self.assertEqual(factory()(payload), (200, {}))
                fake.assert_called_once_with(meter.ROOT / ".env", interpolate=False)
                self.assertIs(meter.HTTPSConnection, connection)
                connection.assert_called_once_with("api.openai.com", timeout=timeout)
                connection.return_value.request.assert_called_once_with(
                    "POST", "/v1/responses", body=json.dumps(payload).encode(),
                    headers={"Content-Type": "application/json", "Authorization": "Bearer fixture"})
                connection.return_value.close.assert_called_once_with()

    def test_distinct_instances_and_sealed_source(self):
        reg = repeat.registration(self.first, 17, 18)
        self.assertEqual(reg["prior_bound_nanos"], 5_842_795_750)
        self.assertEqual(reg["seal"]["source_sha256"], self.old["seal"]["source_sha256"])
        old = self.old["seal"]["seed"]
        for seed, scoring_seed in ((old, 18), (17, self.old["scoring_seed"])):
            with self.assertRaises(ValueError):
                repeat.registration(self.first, seed, scoring_seed)
        for invalid in (compat.PRACTICE, compat.tickets(old, 1)[0]):
            with (patch.object(compat, "tickets", return_value=[invalid]),
                  self.assertRaisesRegex(ValueError, "Reused sample")):
                repeat.registration(self.first, 17, 18)

    def collect(self, interrupt=False):
        sample = compat.tickets(17, trial.N)

        def post(payload):
            if interrupt:
                raise TimeoutError
            ticket = next(t for t in sample if payload["input"].startswith(t.task))
            text = json.dumps(dict(json.loads(compat.demo(ticket)), probe=True))
            return 200, dict(model=payload["model"], service_tier="default", reasoning={"effort": "low"},
                             status="completed", output=[dict(type="message", content=[
                                 dict(type="output_text", text=text)])],
                             usage=dict(input_tokens=120, output_tokens=90,
                                        input_tokens_details=dict(cached_tokens=0, cache_write_tokens=0),
                                        output_tokens_details=dict(reasoning_tokens=2)))

        calls = Mock(side_effect=post)
        with (TemporaryDirectory() as temp, patch.object(repeat, "PRIVATE", Path(temp)),
              patch.object(repeat, "PUBLIC", Path(temp) / "public.json"),
              patch.object(repeat, "credential_location"),
              patch.object(repeat.secrets, "randbits", side_effect=[17, 18]),
              patch.object(repeat, "transport", return_value=calls),
              patch.object(meter, "monotonic", side_effect=count()), redirect_stdout(StringIO())):
            repeat.prepare(self.first)
            for allow, amount in ((False, "15"), (True, "14"), (True, "16")):
                with self.assertRaises(ValueError):
                    repeat.live(self.first, allow, amount)
            with patch.object(compat, "grade_details", side_effect=AssertionError("early score")):
                repeat.live(self.first, True, "15")
            with self.assertRaises(FileExistsError):
                repeat.live(self.first, True, "15")
            record = repeat.result(self.first, repeat.read(Path(temp) / "frozen.json"))
            repeat.save(repeat.PUBLIC, record)
            with self.assertRaisesRegex(ValueError, "already published"):
                repeat.live(self.first, True, "15")
            self.assertEqual(record["physical"]["calls"], calls.call_count)
            return record

    def test_shared_stream_charges_once_and_freeze_replays(self):
        data = self.collect()
        self.assertTrue(data["complete"])
        self.assertEqual(data["physical"]["calls"], 36)
        self.assertEqual(data["campaign_bound_nanos"], 5_842_795_750 + data["physical"]["bound_nanos"])
        self.assertEqual(data["cumulative_bound_nanos"], trial.PRIOR + data["campaign_bound_nanos"])
        for row in data["rows"]:
            self.assertEqual(row["paired"]["both"], 12)
            self.assertEqual(row["automatic"], row["optional"])
        self.assertEqual(repeat.result(self.first, data["frozen"]), data)
        for key in ("prior_bound_nanos", "timeout_seconds", "wrapper_sha256", "original_result"):
            copy = deepcopy(data["frozen"])
            copy["registration"][key] = 0
            with self.assertRaises(ValueError):
                repeat.result(self.first, copy)
        for key in ("bound_nanos", "budget_nanos", "unexpected"):
            with self.assertRaises(ValueError):
                repeat.result(self.first, {**data["frozen"], key: 0})

    def test_timeout_holds_both_reservations_without_backfill(self):
        data = self.collect(interrupt=True)
        self.assertFalse(data["complete"])
        self.assertEqual(data["physical"]["calls"], 1)
        self.assertIsNone(data["physical"]["cost_nanos"])
        self.assertEqual(len(data["frozen"]["assignments"]), 36)
        reserve = meter.bound(trial.schedule(17)[0][1])
        self.assertEqual(data["campaign_bound_nanos"], 5_842_795_750 + reserve)
