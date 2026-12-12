# 11 · Did rollback restore the service?

The new checkout responds to its health check and a single £8 item still
costs £11 delivered. The shop charges £3 shipping per order. What would
you check before accepting the release?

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

The partial rollback restores the old version label but leaves the
new shipping setting in place. Look for `HALT | rollback incomplete`.
Reporting success on the version label alone would leave customers
paying too much. The good candidate passes both probes and stays active.

Add a basket of three items at £8, £2 and £1 to `PROBES`. Write the
expected amount independently before running it. The intended total is
1,400 pence. Which release charges 2,000 pence instead? A successful
probe covers only that example. Persistent data, queued work and external
side effects would need separate recovery checks in a real system.

[Return to the project](../../README.md)
