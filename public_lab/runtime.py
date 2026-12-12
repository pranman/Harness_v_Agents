"""Run a Click source snapshot in a fresh, read-only WebAssembly guest."""

from functools import cache
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
from pathlib import Path
import re
from tempfile import TemporaryDirectory
from threading import Lock, Timer
from urllib.request import Request, urlopen
from zipfile import ZipFile


ARCHIVE = Path(__file__).resolve().parents[1] / ".study-local/wasi/python.zip"
URL = ("https://github.com/brettcannon/cpython-wasi-build/releases/download/"
       "v3.15.2/python-3.15.2-wasi_sdk-33.zip")
SHA256 = "b8a63559c56760bbdc310dedb74fd69d10bcbafae26b705bea0ad353ad256888"
SIZE = 15_528_008
WASMTIME = "51.0.0"
FUEL = 12_000_000_000
MEMORY = 128 * 1024 ** 2
OUTPUT = 65_536
_LOCK = Lock()


class GuestError(ValueError):
    """A guest failed or exceeded its allowance. Setup errors propagate separately."""


def verified(data):
    if sha256(data).hexdigest() != SHA256:
        raise ValueError("CPython WASI archive digest mismatch")
    return data


def fetch():
    """Download only on explicit request. Verify before saving or decompressing."""
    if ARCHIVE.exists():
        verified(ARCHIVE.read_bytes())
        return
    data = bytearray()
    url = URL
    while len(data) < SIZE:
        end = min(len(data) + 4_000_000, SIZE) - 1
        request = Request(url, headers={"Range": f"bytes={len(data)}-{end}"})
        with urlopen(request, timeout=60) as response:
            if response.status == 200 and not data:
                data.extend(response.read(SIZE + 1))
                break
            if response.headers.get("Content-Range") != f"bytes {len(data)}-{end}/{SIZE}":
                raise ValueError("Unexpected archive range")
            data.extend(response.read())
            url = response.url
        if len(data) != end + 1:
            raise ValueError("Incomplete archive range")
    verified(data)
    ARCHIVE.parent.mkdir(parents=True, exist_ok=True)
    with ARCHIVE.open("xb") as stream:
        stream.write(data)


@cache
def _runtime():
    import wasmtime as wasm

    if version("wasmtime") != WASMTIME:
        raise RuntimeError(f"Install wasmtime=={WASMTIME}")
    config = wasm.Config()
    config.consume_fuel = True
    config.epoch_interruption = True
    engine = wasm.Engine(config)
    linker = wasm.Linker(engine)
    linker.define_wasi()
    stdlib = TemporaryDirectory()
    lib = Path(stdlib.name)
    with ZipFile(BytesIO(verified(ARCHIVE.read_bytes()))) as archive:
        module = wasm.Module(engine, archive.read("python.wasm"))
        # Repack the pinned stdlib into a single importable zip.
        prefix = "lib/python3.15/"
        with ZipFile(lib / "python315.zip", "w") as package:
            for name in archive.namelist():
                if name.startswith(prefix) and name.endswith(".py"):
                    package.writestr(name.removeprefix(prefix), archive.read(name))
    # Fuel ticks in guest instructions, not while waiting in a host call.
    # Deny sleeping and sockets, including through inherited descriptors.
    linker.allow_shadowing = True
    for imp in module.imports:
        if imp.name == "poll_oneoff" or imp.name.startswith("sock_"):
            linker.define_func(imp.module, imp.name, imp.type, lambda *_: 52)  # NOSYS
    return wasm, engine, linker, module, stdlib


def _capture(buffer):
    def append(data):
        buffer.extend(data[:OUTPUT + 1 - len(buffer)])
    return append


def execute(sources: dict[str, str], driver: str) -> str:
    """Return untrusted output for checking by the host. Never import a candidate."""
    if (not all(re.fullmatch(r"click/[a-zA-Z_0-9]+\.py", name) for name in sources)
            or sum(map(len, sources.values())) > 1_000_000
            or len(driver) > 128_000 or "\x00" in driver):
        raise ValueError("Bad guest inputs")
    # Serialize guest creation and custom output callbacks. Only the compiled
    # interpreter and read-only stdlib survive a call. No process environment,
    # stdin, project directory or shared scratch space is inherited.
    with _LOCK, TemporaryDirectory() as work:
        wasm, engine, linker, module, stdlib = _runtime()
        with ZipFile(Path(work) / "source.zip", "w") as package:
            for name, source in sources.items():
                package.writestr(name, source)
        out, err = bytearray(), bytearray()
        with wasm.Store(engine) as store:
            store.set_limits(memory_size=MEMORY)
            store.set_fuel(FUEL)
            store.set_epoch_deadline(1)
            config = wasm.WasiConfig()
            config.preopen_dir(stdlib.name, "/lib", fs_mutable=False)
            config.preopen_dir(work, "/work", fs_mutable=False)
            config.argv = ["python", "-S", "-B", "-P", "-c", driver]
            config.env = [("PYTHONHOME", "/"), ("PYTHONHASHSEED", "0"),
                          ("PYTHONPATH", "/work/source.zip")]
            config.stdout_custom = _capture(out)
            config.stderr_custom = _capture(err)
            store.set_wasi(config)
            timer = Timer(12, engine.increment_epoch)
            timer.start()
            try:
                instance = linker.instantiate(store, module)
                instance.exports(store)["_start"](store)
            except wasm.ExitTrap as exc:
                if exc.code:
                    detail = err.decode("utf-8", "replace")[-500:].strip()
                    raise GuestError(f"Guest exit {exc.code}: {detail}") from None
            except wasm.Trap:
                raise GuestError("Guest trap or resource limit") from None
            finally:
                timer.cancel()
                timer.join()
        if max(len(out), len(err)) > OUTPUT:
            raise GuestError("Guest output limit")
        return out.decode("utf-8", "replace")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true", help="Download pinned CPython WASI")
    if parser.parse_args().fetch:
        fetch()
    print(execute({}, "import sys; print(sys.version, sys.platform)").strip())
