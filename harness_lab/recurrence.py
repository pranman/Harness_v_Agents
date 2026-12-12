"""Chapter 12. Prevent duplicate receipt requests in a fictional outbox."""

import argparse
from dataclasses import dataclass


@dataclass(frozen=True)
class Event:
    key: str
    order: str
    action: str = "paid"


FIRST = Event("e1", "A17")
FRESH = Event("e2", "B28")
RESEND = Event("r3", "A17", "resend")
TRACE = (FIRST, FIRST, FRESH, RESEND)
# Approval comes from a separate fixture, never from a flag on an incoming event.
APPROVED = frozenset({RESEND})


class Outbox:
    """One process and a sequential event stream. No actual mail is sent."""

    def __init__(self):
        self.queued = {}
        self.originals = set()

    def receive(self, event):
        if event.key in self.queued:
            if self.queued[event.key] == event:
                return "SKIP repeated event"
            return "REVIEW same ID, different request"
        if event.action == "resend":
            if event not in APPROVED or event.order not in self.originals:
                return "REVIEW missing approval or original receipt"
        elif event.action == "paid":
            if event.order in self.originals:
                return "REVIEW another payment event for this order"
            self.originals.add(event.order)
        else:
            return "REVIEW unknown action"
        self.queued[event.key] = event
        return "QUEUE " + event.action


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exceptions", action="store_true", help="Include three ambiguous events")
    args = parser.parse_args(argv)
    # Two plausible defects. Queue every delivery or keep only one receipt per order.
    print("Fictional outbox | no email")
    print("Queue every delivery |", [event.key for event in TRACE], "| duplicate e1")
    first_per_order = {}
    for event in TRACE:
        first_per_order.setdefault(event.order, event.key)
    print("One per order        |", list(first_per_order.values()), "| loses resend r3")
    events = TRACE
    if args.exceptions:
        events += (Event("e1", "C39"), Event("r4", "A17", "resend"), Event("e5", "A17"))
    outbox = Outbox()
    for event in events:
        print(f"{event.key} | {event.order} | {event.action} | {outbox.receive(event)}")
    print("Event and approval checks |", list(outbox.queued))


if __name__ == "__main__":
    main()
