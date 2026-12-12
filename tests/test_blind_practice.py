"""Checks for #111's one failed, unscored request. No model access."""

from contextlib import redirect_stdout
from io import StringIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from blind_lab import meter, record, trial
from harness_lab.matrix.trial import digest, read
from tools import blind_practice as rider


class PracticeTests(unittest.TestCase):
    def test_registration_and_failure_are_pinned(self):
        self.assertEqual(digest(record.check()), rider.REGISTRATION)
        for reg, phase in ((record.check(), {}), ({}, {})):
            with self.assertRaisesRegex(ValueError, "original #111"):
                rider.replay(phase, reg, practice=True)

    def test_exception_does_not_mask_other_replay_errors(self):
        reg, phase = record.check(), {}
        with (patch.object(rider, "PRACTICE", digest(phase)),
              patch.object(rider, "ORIGINAL_REPLAY", side_effect=ValueError("Unexpected call")) as run,
              self.assertRaisesRegex(ValueError, "Unexpected call")):
            rider.replay(phase, reg, practice=True, full=True)
        run.assert_called_once_with(phase, reg, practice=True, full=True, executor=None)
        with patch.object(rider, "ORIGINAL_REPLAY", return_value=10) as run:
            self.assertEqual(rider.replay(phase, reg, prior=5, full=True), 10)
            run.assert_called_once_with(phase, reg, full=True, prior=5, executor=None)

    def test_stops_known_usage_and_other_errors_are_ineligible(self):
        failed = dict(number=1, model="Terra", status="provider_error", bound_nanos=meter.reserve("Terra"))
        for change in (dict(cost_nanos=0), dict(status="http_401"), dict(status="settings_mismatch"),
                       dict(status="timeout"), dict(bound_nanos=0)):
            with self.assertRaisesRegex(ValueError, "Unexpected practice stop"):
                rider.check_exception(dict(events=[dict(bill=dict(failed, **change), action=None)],
                                           stop=None))
        with self.assertRaisesRegex(ValueError, "Unexpected practice stop"):
            rider.check_exception(dict(events=[dict(bill=failed, action=None)], stop="budget_stop"))

    def test_no_recollection_or_partial_journal(self):
        with (TemporaryDirectory() as folder, patch.object(meter, "PRIVATE", Path(folder)),
              patch.object(meter, "PUBLIC", Path(folder) / "results" / "report.json"),
              patch.object(meter.client, "client", side_effect=AssertionError)):
            (meter.PRIVATE / "practice.json").write_text(json.dumps(dict(events=[], journal=[1])))
            for name in ("practice-attempts.jsonl", "practice-ledger.jsonl"):
                (meter.PRIVATE / name).touch()
            with self.assertRaisesRegex(ValueError, "journal mismatch"):
                rider.check_private()
            (meter.PRIVATE / "attempts.jsonl").touch()
            with (patch.object(sys, "argv", ["rider", "live", "--allow-paid", "--budget-usd", "45"]),
                  self.assertRaisesRegex(ValueError, "already started")):
                rider.main()
            with patch.object(sys, "argv", ["rider", "practice"]), self.assertRaises(SystemExit):
                rider.main()

    @unittest.skipUnless(os.environ.get("BLIND_WASI_TESTS") == "1", "requires the original practice")
    def test_actual_practice_with_no_network_or_grading(self):
        if meter.PUBLIC.exists():
            phase = read(meter.PUBLIC)["frozen"]["practice"]
        else:
            phase = read(meter.PRIVATE / "practice.json")
        reg = record.check(full=True)
        with (patch.object(meter.client, "client", side_effect=AssertionError),
              patch.object(trial.pack, "grade", side_effect=AssertionError), redirect_stdout(StringIO())):
            self.assertEqual(rider.replay(phase, reg, practice=True, full=True), rider.BOUND)
            with patch.object(trial.pack, "test", side_effect=AssertionError):
                self.assertEqual(rider.replay(phase, reg, practice=True), rider.BOUND)
            with self.assertRaisesRegex(ValueError, "all model formats"):
                record.replay(phase, reg, practice=True)


if __name__ == "__main__":
    unittest.main()
