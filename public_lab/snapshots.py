"""Prepare immutable upstream inputs without installing or importing Click."""

from hashlib import sha256
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from harness_lab._click_history import SOURCE, Inconclusive, _copy_sources, _run


HERE = Path(__file__).resolve().parent
CACHE = HERE.parent / ".study-local" / "public-click"
PINS = json.loads((HERE / "pins.json").read_bytes())


def snapshot(task_id: str, version: str = "base") -> dict[str, str]:
    """Always check content, including for offline reads from a populated cache."""
    pin = PINS[task_id]
    path = CACHE / (pin[version] + ".json")
    if not path.is_file():
        raise Inconclusive("prepare Click sources with python -m public_lab.cases --repo PATH or --fetch")
    data = path.read_bytes()
    if sha256(data).hexdigest() != pin[version + "_sha256"]:
        raise Inconclusive(f"source digest mismatch for {task_id} {version}")
    return json.loads(data)


def prepare(local: Path | None) -> None:
    """Use isolated Git config and only read Python blobs at the listed revisions."""
    env = {key: os.environ[key] for key in ("PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP")
           if key in os.environ}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_TERMINAL_PROMPT="0", GIT_ALLOW_PROTOCOL="https" if local is None else "")
    with TemporaryDirectory(prefix="click-sources-") as folder:
        root = Path(folder)

        def git(*args, **options):
            return _run(["git", *args], root, env, **options)

        git("init", "-q", "--bare", "--template=")
        if local is None:
            git("fetch", "--quiet", "--depth=2", "--no-tags", "--no-recurse-submodules",
                SOURCE, *(p["fixed"] for p in PINS.values()), timeout=120)
        else:
            bare = local / ".git" if (local / ".git").is_dir() else local
            objects = (bare / "objects").resolve()
            if not objects.is_dir() or os.pathsep in str(objects):
                raise Inconclusive("expected a full Click checkout or bare repository")
            env["GIT_ALTERNATE_OBJECT_DIRECTORIES"] = str(objects)

        CACHE.mkdir(parents=True, exist_ok=True)
        for task_id, pin in PINS.items():
            if git("rev-parse", pin["fixed"] + "^1").decode().strip() != pin["base"]:
                raise Inconclusive(f"wrong first parent for {task_id}")
            for version in ("base", "fixed"):
                revision = pin[version]
                target = root / revision
                target.mkdir()
                _copy_sources(git, revision, target)
                files = {"click/" + p.name: p.read_bytes().decode() for p in target.iterdir()}
                data = json.dumps(files, sort_keys=True).encode()
                if sha256(data).hexdigest() != pin[version + "_sha256"]:
                    raise Inconclusive(f"unexpected Click sources for {task_id} {version}")
                (CACHE / (revision + ".json")).write_bytes(data)
