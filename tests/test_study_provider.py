import unittest
from unittest.mock import Mock

from harness_lab.study.provider import MODEL, OpenAI, RESERVE, usage_bound


def response():
    return dict(model=MODEL, service_tier="default", status="completed",
                usage=dict(input_tokens=12, output_tokens=6),
                output=[dict(type="message", content=[dict(type="output_text", text="{}")])])


class SpendingTests(unittest.TestCase):
    def test_invalid_budgets_and_opt_out(self):
        transport = Mock()
        for budget in (None, -1, "0", "0.01", "NaN", "1e9", "-5", "0.289594799"):
            with self.assertRaises(ValueError):
                OpenAI(opt_in=True, budget=budget, transport=transport)
        with self.assertRaises(ValueError):
            OpenAI(opt_in=False, budget="5", transport=transport)
        transport.assert_not_called()

    def test_exact_reservation_and_stop_before_next_call(self):
        transport = Mock(return_value=response())
        client = OpenAI(opt_in=True, budget="0.289594800", transport=transport)
        text, entry = client.ask("C", "build", "JSON")
        self.assertEqual(text, "{}")
        self.assertEqual(entry["bound_nanos"], usage_bound(12, 6))
        self.assertEqual(client.spent_bound, entry["bound_nanos"])
        self.assertEqual(client.ask("A", "ticket", "JSON")[1]["status"], "budget_stop")
        transport.assert_called_once()
        payload = transport.call_args.args[0]
        self.assertFalse(payload["store"])
        self.assertEqual(payload["tools"], [])
        self.assertEqual(payload["max_output_tokens"], 1024)

    def test_frozen_capabilities_are_denied(self):
        transport = Mock()
        client = OpenAI(opt_in=True, budget="5", transport=transport)
        for arm, phase in [("D", "ticket"), ("C", "ticket"), ("D", "build"), ("A", "build")]:
            with self.assertRaises(PermissionError):
                client.ask(arm, phase, "JSON")
        transport.assert_not_called()

    def test_ambiguous_charges_keep_the_full_reserve(self):
        for result in (TimeoutError("private"), ValueError("private"), {},
                       dict(response(), usage={"input_tokens": -1, "output_tokens": 10}),
                       dict(response(), usage={"input_tokens": 2, "output_tokens": 1025}),
                       dict(response(), model="unexpected")):
            transport = Mock(side_effect=[result])
            client = OpenAI(opt_in=True, budget="0.30", transport=transport)
            text, entry = client.ask("B", "ticket", "JSON")
            self.assertIsNone(text)
            self.assertNotIn("private", str(entry))
            self.assertEqual(client.spent_bound, RESERVE)
            self.assertEqual(client.ask("A", "ticket", "JSON")[1]["calls"], 0)
            transport.assert_called_once()
