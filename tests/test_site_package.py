"""The release ZIP contains only the reviewed browser files from one Git tree."""

from io import BytesIO
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from tools import package_site


class SitePackageTests(unittest.TestCase):
    def setUp(self):
        self.tree = b"".join(
            f"100644 blob {i:040x}\t{name}\0".encode()
            for i, name in enumerate(package_site.ASSETS)
        )

    def test_committed_bytes_only_and_stable_metadata(self):
        def git(command, *args):
            if command == "ls-tree":
                self.assertEqual(args[-1], "example:site")
                return self.tree
            self.assertEqual((command, args[0]), ("cat-file", "blob"))
            return bytes.fromhex(args[1])

        with patch.object(package_site, "git", git):
            data = package_site.build("example")
            self.assertEqual(data, package_site.build("example"))
        with ZipFile(BytesIO(data)) as archive:
            self.assertIn("index.html", archive.namelist())
            self.assertEqual(len([p for p in archive.namelist() if p.endswith("-OFL.txt")]), 2)
            self.assertEqual(archive.namelist(), list(package_site.ASSETS))
            for i, name in enumerate(package_site.ASSETS):
                self.assertEqual(archive.read(name), i.to_bytes(20, "big"))

    def test_unknown_missing_or_linked_files_stop_before_any_blob_is_read(self):
        for tree in (
            self.tree + b"100644 blob 1234\tworking-notes.txt\0",
            self.tree.split(b"\0", 1)[1],
            self.tree.replace(b"100644", b"120000", 1),
        ):
            with patch.object(package_site, "git", return_value=tree) as git:
                with self.assertRaises(ValueError):
                    package_site.build("example")
                git.assert_called_once()
