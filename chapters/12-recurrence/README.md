# 12 · A receipt retry and a request for another copy

If a worker gets the same payment notification twice, I’d want it to
queue one receipt. If the customer then asks for another copy, I’d
want to be able to send it. A rule allowing one receipt per order
would block that second request.

The simulation runs offline with Python 3.11 or newer from the
repository root. It uses fictional records and sends no email.

| Delivery | Order | Request | Expected decision |
| --- | --- | --- | --- |
| e1 | A17 | Payment confirmed | Queue the original |
| e1 | A17 | Exact retry | Skip |
| e2 | B28 | New payment | Queue a fresh receipt |
| r3 | A17 | Separately approved resend | Queue the requested copy |

```sh
python -m harness_lab.recurrence
```

Queuing a receipt for every event gives me four. Limiting each order to
one receipt gives me two. The [revised handler](../../harness_lab/recurrence.py) queues exactly
`['e1', 'e2', 'r3']`. It remembers the event ID **and** the request,
checks for a previous original, and looks for a matching resend approval
in a separate fixture.

## Retries and conflicting requests <a id="challenge-the-fix"></a>

```sh
python -m harness_lab.recurrence --exceptions
```

Three more events require review. One reuses `e1` for another order,
one requests an unapproved resend, and one reports a second payment
event for A17 with a new ID. The outbox must remain unchanged.
Adding `RESEND` a second time to `TRACE` repeats the approved request.
I’d still expect just the original and one extra copy for A17.

The example covers one sequential process. Its memory disappears on
restart. A real queue needs durable event identity and an atomic way to
record a request alongside its pending delivery. Provider retries and
actual delivery need separate tests. An outbox entry alone proves only
that a request was queued.

[Inspect the counterexamples](../../tests/test_recurrence.py) · [Return to the project](../../README.md)
