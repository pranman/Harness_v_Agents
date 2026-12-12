# 12 · Prevent the repeat and keep the exception

A worker queues a receipt, then receives the same order event again.
A customer later asks for another copy. Should both requests be blocked?

Predict which events below belong in the outbox. Run the simulation
offline with Python 3.11 or newer from the repository root. It uses
fictional records and sends no email.

| Delivery | Order | Request | Expected decision |
| --- | --- | --- | --- |
| e1 | A17 | Payment confirmed | Queue the original |
| e1 | A17 | Exact retry | Skip |
| e2 | B28 | New payment | Queue a fresh receipt |
| r3 | A17 | Separately approved resend | Queue the requested copy |

```sh
python -m harness_lab.recurrence
```

The naive handler queues four receipts. A rule allowing only one receipt
per order queues two and blocks a legitimate resend. The
[revised handler](../../harness_lab/recurrence.py) queues exactly
`['e1', 'e2', 'r3']`. It remembers the event ID **and** the request,
checks for a previous original, and looks for a matching resend approval
in a separate fixture.

## Challenge the fix

```sh
python -m harness_lab.recurrence --exceptions
```

Three more events require review. One reuses `e1` for another order,
one requests an unapproved resend, and one reports a second payment
event for A17 with a new ID. The outbox must remain unchanged.
Try adding `RESEND` a second time to `TRACE`. An approved request can
itself be retried. How many copies should appear?

The example covers one sequential process. Its memory disappears on
restart. A real queue needs durable event identity and an atomic way to
record a request alongside its pending delivery. Provider retries and
actual delivery need separate tests. An outbox entry alone proves only
that a request was queued.

[Inspect the counterexamples](../../tests/test_recurrence.py) · [Return to the project](../../README.md)
