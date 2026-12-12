"""Run isolation checks when the optional, pinned WASI runtime is installed."""

from importlib.util import find_spec
import unittest
from unittest.mock import patch

from public_lab import runtime


class RuntimeInputs(unittest.TestCase):
    def test_checks_archive_before_loading(self):
        with self.assertRaisesRegex(ValueError, "digest"):
            runtime.verified(b"unverified")

    def test_rejects_non_package_paths(self):
        for path in ("../outside.py", "click/../outside.py", "click/other.zip", "os.py"):
            with self.subTest(path=path), self.assertRaises(ValueError):
                runtime.execute({path: "pass"}, "")


@unittest.skipUnless(runtime.ARCHIVE.is_file() and find_spec("wasmtime"),
                     "Run python -m public_lab.runtime --fetch with wasmtime installed")
class Isolation(unittest.TestCase):
    def test_only_fixed_environment_and_read_only_inputs(self):
        with patch.dict("os.environ", {"HOST_ONLY": "sentinel"}):
            result = runtime.execute({"click/__init__.py": "x=42"}, """
import os, sys, click
assert sys.platform == 'wasi' and click.x == 42
assert set(os.environ) == {'PYTHONHOME', 'PYTHONPATH', 'PYTHONHASHSEED'}
assert os.listdir('/work') == ['source.zip']
for path, mode in [('/work/new', 'w'), ('/work/source.zip', 'a'),
                   ('/lib/new', 'w'), ('/outside', 'r'), ('../AGENTS.md', 'r')]:
    try:
        open(path, mode)
    except OSError:
        continue
    raise AssertionError(path)
print('ok')
""")
        self.assertEqual(result, "ok\n")
        with self.assertRaisesRegex(runtime.GuestError, "ModuleNotFoundError"):
            runtime.execute({}, "import click")

    def test_failed_code_and_limits(self):
        with self.assertRaisesRegex(runtime.GuestError, "Guest exit"):
            runtime.execute({}, "raise ValueError('bad input')")
        with self.assertRaisesRegex(runtime.GuestError, "output limit"):
            runtime.execute({}, "print('x' * 65537)")
        with patch.object(runtime, "FUEL", 1_000):
            with self.assertRaisesRegex(runtime.GuestError, "resource limit"):
                runtime.execute({}, "while True: pass")


if __name__ == "__main__":
    unittest.main()
