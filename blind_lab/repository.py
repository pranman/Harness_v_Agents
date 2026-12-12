"""Rebuild complete parent trees from Git objects, without a checkout or installation."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from harness_lab._click_history import SOURCE, Inconclusive, _run
from public_lab import snapshots


HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / ".study-local" / "blind-click"


def _read_tree(git, revision: str) -> bytes:
    entries = []
    for entry in git("ls-tree", "-rz", revision).rstrip(b"\0").split(b"\0"):
        metadata, path = entry.split(b"\t", 1)
        mode, kind, oid = metadata.split()
        if kind != b"blob" or mode not in (b"100644", b"100755"):
            raise Inconclusive("expected regular files only")
        entries.append((oid, mode.decode(), path.decode()))
    stream = BytesIO(git("cat-file", "--batch", data=b"".join(k + b"\n" for k, _, _ in entries)))
    files = {}
    for oid, mode, path in entries:
        actual, kind, size = stream.readline().split()
        data = stream.read(int(size))
        if actual != oid or kind != b"blob" or len(data) != int(size) or stream.read(1) != b"\n":
            raise Inconclusive("unexpected Git object stream")
        if path in ("examples/imagepipe/example01.jpg", "examples/imagepipe/example02.jpg"):
            text = f"[binary JPEG, {len(data)} bytes, sha256 {sha256(data).hexdigest()}]"
        else:
            text = data.decode("utf-8")
        files[path] = [mode, text]
    return json.dumps(files, sort_keys=True).encode()


def _verified(task: str, raw: bytes) -> dict[str, str]:
    digests = json.loads((HERE / "trees.json").read_bytes())
    if sha256(raw).hexdigest() != digests[task]:
        raise Inconclusive(f"repository digest mismatch for {task}")
    files = {name: text for name, (_, text) in json.loads(raw).items()}
    modules = {name[4:]: text for name, text in files.items()
               if name.startswith("src/click/") and name.endswith(".py")}
    if modules != snapshots.snapshot(task):
        raise Inconclusive(f"repository and execution sources differ for {task}")
    return files


def tree(task: str) -> dict[str, str]:
    """No live checkout, host paths, Git history or post-repair files."""
    path = CACHE / (snapshots.PINS[task]["base"] + ".json")
    if not path.is_file():
        raise Inconclusive("prepare Click trees with python -m blind_lab.repository --repo PATH or --fetch")
    return _verified(task, path.read_bytes())


def prepare(local: Path | None) -> None:
    """Fetch exactly the registered revisions or read a local Git object store."""
    env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP")
           if k in os.environ}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="https" if local is None else "")
    with TemporaryDirectory(prefix="blind-click-") as folder:
        root = Path(folder)

        def git(*args, **options):
            return _run(["git", *args], root, env, **options)

        git("init", "-q", "--bare", "--template=")
        if local is None:
            git("fetch", "--quiet", "--depth=2", "--no-tags", "--no-recurse-submodules",
                SOURCE, *(p["fixed"] for p in snapshots.PINS.values()), timeout=120)
        else:
            bare = local / ".git" if (local / ".git").is_dir() else local
            objects = (bare / "objects").resolve()
            if not objects.is_dir() or os.pathsep in str(objects):
                raise Inconclusive("expected a full Click checkout or bare repository")
            env["GIT_ALTERNATE_OBJECT_DIRECTORIES"] = str(objects)

        # Also verify every first parent and both executable source snapshots
        # against the earlier study, before accepting any new browse data.
        snapshots.prepare(local or root)
        CACHE.mkdir(parents=True, exist_ok=True)
        for task, pin in snapshots.PINS.items():
            raw = _read_tree(git, pin["base"])
            _verified(task, raw)
            (CACHE / (pin["base"] + ".json")).write_bytes(raw)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    origin = parser.add_mutually_exclusive_group()
    origin.add_argument("--repo", type=Path, help="read a full Click clone")
    origin.add_argument("--fetch", action="store_true", help="download the pinned revisions")
    args = parser.parse_args()
    if args.repo or args.fetch:
        prepare(args.repo)
    for name in snapshots.PINS:
        paths = tree(name)
        print(name, len(paths), "tracked files,", sum(k.startswith("tests/") for k in paths),
              "under tests/")
