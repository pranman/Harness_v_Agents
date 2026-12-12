"""Rebuild the single Workbench download from its five reviewed text files."""

from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples/database-reader"
OUTPUT = ROOT / "site/database-reader.zip"
FILES = ("README.md", "orders.py", "test_orders.py", "test_export_harness.py", "database-prompt.txt")


def build():
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        for name in FILES:
            path = SOURCE / name
            if path.is_symlink() or not path.is_file():
                raise ValueError(f"Expected a regular file at {path}")
            # Fix metadata and line endings across Windows and Unix checkouts.
            info = ZipInfo("database-reader/" + name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, path.read_text(encoding="utf-8"))
    return buffer.getvalue()


if __name__ == "__main__":
    OUTPUT.write_bytes(build())
