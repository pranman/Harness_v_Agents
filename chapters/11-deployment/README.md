# 11 · Did rollback restore the service?

The shop charges £3 for delivery per order. After a release, the
checkout still passed its health check and quoted £11 for an £8 item.
It was only when I put a second one in the basket that the price was
wrong. I used the same basket to check the rollback.

Run the simulation from the repository root with Python 3.11 or newer.
Everything lives in memory. It cannot contact a service or deploy anything.

```sh
python -m harness_lab.deployment
```

| Stage | Health | One item | Two items | Decision |
| --- | --- | --- | --- | --- |
| Baseline v1 | Green | £11 | £19 | Record the working state |
| Candidate v2 | Green | £11 | £22 | Reject the release |
| Rollback v1 | Green | £11 | £19 | Confirm recovery |

The candidate charges postage **per item**. With a single item, both
rules produce exactly £11. A two-item basket exposes the extra £3.
The [simulation](../../harness_lab/deployment.py) checks fixed expected
totals before and after the change, then compares the restored version,
configuration, health and prices with the recorded working state.

## Try a partial rollback

```sh
python -m harness_lab.deployment --case partial
python -m harness_lab.deployment --case good
```

The partial rollback restores the old version label and leaves the
new shipping setting in place. The script reports `HALT | rollback incomplete`.
Customers would still pay too much. The good candidate passes both
checks and stays active.

Another basket to add to `PROBES` is three items at £8, £2 and £1.
I’d expect 1,400 pence including delivery. Charging for delivery three
times brings that to 2,000 pence. In a real service I’d also need to
check what happened to stored data, queued work and requests already
sent to other services.

[Return to the project](../../README.md)
