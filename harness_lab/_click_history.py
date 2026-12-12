"""Read an upstream commit graph without checking out or installing Click."""

from collections.abc import Callable
from contextlib import contextmanager
from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory


SOURCE = "https://github.com/pallets/click.git"
START = "219206a18666624072fdbb803901e5eb7ce575a1"  # 8.2.0
END = "fd183b2ced1cb5857784fe7fb22f4982f671f098"  # 8.2.1
REPAIR = "2a0e3ba907927ade6951d5732b775f11b54cb766"  # PR 2940


class Inconclusive(Exception):
    """Infrastructure failures and unfamiliar answers cannot vote in a bisect."""


def _run(command, directory, env, *, data=b"", timeout=10):
    try:
        result = subprocess.run(command, cwd=directory, env=env, input=data,
                                capture_output=True, timeout=timeout, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        # Do not print arbitrary output or local settings on failure.
        raise Inconclusive(f"{command[1]} failed ({type(exc).__name__})") from exc
    return result.stdout


@contextmanager
def repository(local: Path | None):
    """Use a private bare repo. A local checkout supplies only its object store."""
    with TemporaryDirectory(prefix="click-case-") as folder:
        root = Path(folder)
        env = {k: os.environ[k] for k in ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP")
               if k in os.environ}
        config = dict(env, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                      GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="https" if local is None else "")
        _run(["git", "init", "-q", "--bare", "--template="], root, config)

        def git(*args, **options):
            return _run(["git", *args], root, config, **options)

        if local is None:
            for revision, depth in ((END, 54), (REPAIR, 2)):
                git("fetch", "--quiet", "--no-tags", "--no-recurse-submodules",
                    f"--depth={depth}", SOURCE, revision, timeout=60)
        else:
            git_dir = local / ".git" if (local / ".git").is_dir() else local
            objects = (git_dir / "objects").resolve()
            if not objects.is_dir() or os.pathsep in str(objects):
                raise Inconclusive("expected a Click checkout or bare repository")
            config["GIT_ALTERNATE_OBJECT_DIRECTORIES"] = str(objects)

        # Require the complete release interval even when a local clone is shallow.
        if git("rev-list", "--count", f"{START}..{END}").strip() != b"35":
            raise Inconclusive("incomplete Click history")
        git("cat-file", "-e", f"{REPAIR}^1:src/click")
        yield History(git, root, env)


def _copy_sources(git, sha: str, target: Path):
    """Read regular Python blobs directly, bypassing checkout filters and archives."""
    files = {}
    size = 0
    for row in git("ls-tree", "-l", f"{sha}:src/click").decode().splitlines():
        meta, name = row.split("\t", 1)
        if not name.endswith(".py"):
            continue
        mode, kind, oid, length = meta.split()
        if (mode != "100644" or kind != "blob"
                or not re.fullmatch(r"[A-Za-z_]\w*\.py", name, re.ASCII)):
            raise Inconclusive("unexpected source entry")
        size += int(length)
        files[name] = (oid, int(length))
    if "__init__.py" not in files or len(files) > 40 or size > 2_000_000:
        raise Inconclusive("unexpected Click source tree")

    requests = "".join(f"{oid}\n" for oid, _ in files.values())
    batch = git("cat-file", "--batch", data=requests.encode())
    offset = 0
    for name, (oid, length) in files.items():
        header = f"{oid} blob {length}\n".encode()
        if not batch.startswith(header, offset):
            raise Inconclusive("missing Git object")
        offset += len(header)
        (target / name).write_bytes(batch[offset:offset + length])
        offset += length + 1
    if offset != len(batch):
        raise Inconclusive("incomplete source snapshot")


@dataclass
class History:
    git: Callable
    root: Path
    env: dict

    def parents(self, sha: str) -> list[str]:
        return self.git("rev-list", "--parents", "-n", "1", sha).decode().split()[1:]

    def observe(self, sha: str) -> dict:
        probe = Path(__file__).with_name("_click_probe.py").resolve()
        with TemporaryDirectory(dir=self.root) as work:
            target = Path(work) / "click"
            target.mkdir()
            _copy_sources(self.git, sha, target)
            command = [sys.executable, "-IBS", str(probe)]
            first = _run(command, work, self.env, timeout=5)
            if len(first) > 16384 or first != _run(command, work, self.env, timeout=5):
                raise Inconclusive(f"unreliable observations at {sha}")
            return json.loads(first)


def bisect(history: History, changed: Callable[[str], bool]) -> tuple[str, list[tuple[str, bool]]]:
    """Find a single transition on a DAG. Git chooses each remaining midpoint."""
    if changed(START) or not changed(END):
        raise Inconclusive("the release endpoints did not reproduce the change")
    exclusions = ["^" + START]
    high = END
    trace = []
    for _ in range(35):
        mid = history.git("rev-list", "--bisect", high, *exclusions).decode().strip()
        if mid == high:
            parents = history.parents(high)
            if not parents or any(changed(parent) for parent in parents):
                raise Inconclusive("the transition was not confirmed against its parents")
            return high, trace
        if not re.fullmatch("[0-9a-f]{40}", mid):
            raise Inconclusive("expected one candidate commit")
        moved = changed(mid)
        trace.append((mid, moved))
        if moved:
            high = mid
        else:
            exclusions.append("^" + mid)
    raise Inconclusive("search exceeded the pinned range")
