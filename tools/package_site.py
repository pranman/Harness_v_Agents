"""Package the static guide from a single commit without reading working files."""

import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess
from zipfile import ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
ASSETS = (
    "article.css", "article.js", "tickets.svg",
    "compare.html", "compare.css", "compare.js", "measurements.js",
    "index.html", "results.html", "research.html", "evidence.html", "review.html", "workbench.html", "costs.html",
    "case.html", "case.css", "confirmation.html", "builds.html", "builds.css", "builds.js",
    "mark.svg", "paths.svg", "navigation.js", "review.css",
    "guide.css", "costs.css", "challenges.css", "pilot.css", "database-reader.zip",
    "guide.js", "costs.js", "challenges.js", "evidence.js", "record.js", "pilot.js",
    "guide/index.html", "guide/reader.css", "guide/prompt.js",
    "guide/01-payments.html", "guide/02-regression.html", "guide/03-build-logs.html",
    "guide/04-queries.html", "guide/05-mutation.html", "guide/06-api.html",
    "guide/07-intermittent.html", "guide/08-performance.html", "guide/09-migration.html",
    "guide/10-reconciliation.html", "guide/11-deployment.html", "guide/12-recurrence.html",
    "guide/13-economics.html", "guide/14-judgement.html", "guide/15-click.html",
    "guide/build.html", "guide/build-confirmation.html", "guide/build-logs.html",
    "guide/contract.html", "guide/contributing.html", "guide/methods.html",
    "guide/replicate.html", "guide/research.html", "guide/study.html",
    "fonts/dm-sans-latin-wght-normal.woff2", "fonts/dm-sans-OFL.txt",
    "fonts/source-serif-4-latin-wght-normal.woff2",
    "fonts/source-serif-4-latin-wght-italic.woff2", "fonts/source-serif-4-OFL.txt",
)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def build(revision):
    entries = git("ls-tree", "-r", "-z", f"{revision}:site").split(b"\0")
    blobs = {}
    for entry in filter(None, entries):
        metadata, path = entry.split(b"\t", 1)
        mode, kind, oid = metadata.split()
        if mode != b"100644" or kind != b"blob":
            raise ValueError("Expected regular, non-executable files under site/")
        blobs[path.decode()] = oid.decode()
    if set(blobs) != set(ASSETS):
        raise ValueError("Review the tracked site files against ASSETS before packaging")

    files = {name: git("cat-file", "blob", blobs[name]) for name in ASSETS}
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        for name, content in files.items():
            # Pin timestamps, permissions and platform for identical bytes on each OS.
            info = ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, content)
    with ZipFile(buffer) as archive:
        if archive.namelist() != list(ASSETS) or any(
            archive.read(name) != data for name, data in files.items()
        ):
            raise ValueError("The ZIP does not match the committed guide")
    return buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new ZIP path outside the checkout")
    args = parser.parse_args()
    revision = git("rev-parse", "--verify", "HEAD").decode().strip()
    try:
        data = build(revision)
        with args.output.open("xb") as output:
            output.write(data)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(f"Commit {revision}\nFiles {len(ASSETS)}\nSHA-256 {sha256(data).hexdigest()}")


if __name__ == "__main__":
    main()
