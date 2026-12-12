# Can a test tell two repairs apart?

Click needs to turn `"3 4"` into a pair of integers. I can fix that example
with `value.split()`. It even works with tabs and repeated spaces. But a
caller who declares `:` as the separator still can't use `"left:right"`.
A second repair respects the separator and then splits a plain single-value
option too. Now `"two words"` stops working.

I made two deliberately flawed versions of each of the
[eight upstream fixes](../public_lab/CASES.md) before the new trial. Each
changes one line. I used the [existing calls](../public_lab/checks.py) to
choose versions that distinguish two kinds of mistake.

* A **partial repair** passes the check for the reported symptom and every
  previously working call. It misses at least one related defect.
* A **regression** fixes every targeted defect and breaks at least one
  previously working call.

Both versions start from the same upstream fix. The practice ticket has
neither. During development the model gets no access to these versions or
their results. After submission the same two versions challenge both arms.
The question is whether the submitted tests can catch these particular
mistakes while accepting the upstream repair. These are constructed examples
from eight related tickets in one library. They give no estimate of how often
developers make such mistakes.

| Ticket | What the partial repair misses | What the regression breaks |
| --- | --- | --- |
| switches | The first explicit default blocks a later explicit one. | A false command-line value loses its command-line origin. |
| maps | Whitespace splitting ignores the type's custom separator. | A single string option gets split too. |
| cleanup | An exception disappears even if no resource suppresses it. | An explicit `close()` now returns the exit stack's result. |
| variadic | Reading the raw default skips a callable factory. | An empty tuple satisfies a required variadic argument. |
| source | An eager callback on an unexposed option misses its source. | An earlier callback's value gets overwritten because it had no recorded source. |
| wrapping | A long styled word gets cut by raw string length. | A long word at the start of a line gets split even when splitting is disabled. |
| activation | A non-boolean flag treats a false environment setting as absent. | Uppercase boolean settings lose case-insensitive matching. |
| callbacks | Restoring missing keys discards edits made inside the callback. | With every input present, Click ignores the callback's return value. |

## Check all four versions

The [upstream hashes](../public_lab/pins.json) pin the parent and fixed
sources. [Each edit](variants.py) specifies the file, line, original text,
replacement and SHA-256 of the complete resulting package. The
[integration test](../tests/test_blind_variants.py) compares the exact
failed call IDs and checks the two categories separately in WASI.

| Version across all eight tickets | Defect checks passed | Previously working calls passed |
| --- | ---: | ---: |
| Parent | 0/85 | 58/58 |
| Upstream fix | 85/85 | 58/58 |
| Partial repair | 66/85 | 58/58 |
| Regression | 85/85 | 45/58 |

After [preparing the pinned Click sources and WASI](../public_lab/CASES.md#reproduce-both-controls),
run this from the repository root in PowerShell. It works offline.

```powershell
$env:BLIND_WASI_TESTS = '1'
python -m unittest discover -s tests -p test_blind_variants.py -v
```

On a POSIX shell use `export BLIND_WASI_TESTS=1` before the Python command.
Without that setting, only the two small checks of the panel and hash
verification run.
