"""The one test Git runs against every generated checkout revision."""

import sys
from pathlib import Path


def probe():
    sys.path.insert(0, str(Path.cwd()))
    try:
        from checkout import total
    except ModuleNotFoundError as error:
        if error.name != "rate_card":
            raise
        print("SKIP   missing rate_card, checkout never ran")
        return 125

    actual = total(5000)
    print(f"{'GOOD' if actual == 5000 else 'BAD '}   5000p basket costs {actual}p")
    return 0 if actual == 5000 else 1


if __name__ == "__main__":
    try:
        status = probe()
    except Exception:
        # A broken test must abort the search rather than label a commit bad.
        import traceback
        traceback.print_exc()
        status = 128
    raise SystemExit(status)
