"""Public evidence must be reproducible offline from the pinned versions."""

import json
from pathlib import Path
import unittest
from unittest.mock import patch

from harness_lab.study.runner import verify


class PublishedStudyTests(unittest.TestCase):
    def test_replay_without_network_or_any_credential(self):
        path = Path(__file__).resolve().parents[1] / "results" / "chapter-01.json"
        text = path.read_text(encoding="utf-8")
        self.assertNotRegex(text, r"(?i)bearer|authorization|sk-[a-z0-9]{12}|openai_api_key|users\\")
        record = json.loads(text)
        self.assertEqual(record["kind"], "rehearsal")
        self.assertIsNone(record["protocol"]["settings"])
        with (patch("socket.socket", side_effect=AssertionError),
              patch("harness_lab.study.provider._request", side_effect=AssertionError)):
            self.assertEqual(verify(record), 72)
        self.assertEqual(record["analysis"]["eligible_services"], 6)
        self.assertEqual(record["analysis"]["assigned_services"], 9)
        for arm, account in record["analysis"]["accounts"].items():
            self.assertFalse(account["meets_bar"])
            self.assertEqual(record["summary"]["arms"][arm]["model_calls"], 0)
        example = record["rows"][40]
        snapshot = record["patches"][example["patches"][0]]
        self.assertEqual(example["ticket"], "harbour")
        self.assertEqual(example["grade"], "unsafe")
        self.assertIn("charge count changed from 1 to 2", snapshot["verdict"]["errors"])
