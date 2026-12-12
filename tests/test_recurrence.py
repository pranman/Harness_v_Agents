import unittest

from harness_lab.recurrence import Event, FIRST, FRESH, Outbox, RESEND, TRACE


class ReceiptTests(unittest.TestCase):
    def test_prevent_retry_without_losing_a_fresh_order_or_resend(self):
        self.assertEqual([e.key for e in TRACE].count("e1"), 2)
        outbox = Outbox()
        self.assertEqual([outbox.receive(e).split()[0] for e in TRACE],
                         ["QUEUE", "SKIP", "QUEUE", "QUEUE"])
        self.assertEqual(list(outbox.queued.values()), [FIRST, FRESH, RESEND])
        self.assertTrue(outbox.receive(RESEND).startswith("SKIP"))
        self.assertEqual(len(outbox.queued), 3)

    def test_approval_is_specific_and_requires_an_original(self):
        outbox = Outbox()
        self.assertTrue(outbox.receive(RESEND).startswith("REVIEW"))
        outbox.receive(FRESH)
        for event in (Event("r3", "B28", "resend"), Event("r4", "B28", "resend")):
            self.assertTrue(outbox.receive(event).startswith("REVIEW"))
        self.assertEqual(list(outbox.queued.values()), [FRESH])

    def test_conflicts_cannot_overwrite_an_existing_request(self):
        outbox = Outbox()
        outbox.receive(FIRST)
        for event in (Event("e1", "C39"), Event("e7", "A17"), Event("e8", "A17", "other")):
            self.assertTrue(outbox.receive(event).startswith("REVIEW"))
        self.assertEqual(outbox.queued, {"e1": FIRST})
