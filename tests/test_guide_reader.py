"""Verify the offline reader with only the standard library."""

from html import unescape
from html.parser import HTMLParser
from pathlib import Path
import re
import unittest
from urllib.parse import urlsplit

from tools import package_site, render_guide


ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
GUIDE = SITE / "guide"


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = []
        self.references = []
        self.html = path.read_text(encoding="utf-8")
        self.feed(self.html)
        self.close()

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        for key in ("href", "src"):
            if key in attrs:
                self.references.append((tag, attrs[key]))


class GuideReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {p: Page(p) for p in GUIDE.glob("*.html")}

    def test_published_reader_includes_every_lesson(self):
        index = self.pages[GUIDE / "index.html"].html
        paths = sorted((ROOT / "chapters").glob("*/README.md"))
        self.assertEqual(len(paths), 15)
        self.assertEqual([p.parent.name for p in paths], list(render_guide.LESSONS))
        sequence = ["index", *render_guide.LESSONS, "build"]
        for i, path in enumerate(paths, 1):
            slug = path.parent.name
            self.assertIn(f'href="{slug}.html"', index)
            chapter = self.pages[GUIDE / f"{slug}.html"].html
            self.assertIn(f'rel="prev" href="{sequence[i-1]}.html"', chapter)
            self.assertIn(f'rel="next" href="{sequence[i+1]}.html"', chapter)
            if i not in (13, 14):
                self.assertIn(f'href="../compare.html#luna-{i:02d}"', chapter)
        assets = [path for path in package_site.ASSETS if path.startswith("guide/")]
        expected = [f"guide/{slug}.html" for slug in render_guide.SOURCES]
        self.assertCountEqual(assets, ["guide/index.html", "guide/reader.css", *expected])

    def test_headers_and_commands_are_present_verbatim(self):
        for slug, source in render_guide.SOURCES.items():
            with self.subTest(source=source):
                md = (ROOT / source).read_text(encoding="utf-8")
                html = self.pages[GUIDE / f"{slug}.html"].html
                expected = [block for _, block in re.findall(
                    r"^(```|~~~)\w*\n(.*?)^\1", md, re.S | re.M)]
                actual = re.findall(r"<pre[^>]*><code[^>]*>(.*?)</code></pre>", html, re.S)
                self.assertEqual([unescape(block) for block in actual], expected)
                self.assertEqual(html.count("<h2 "), len(re.findall("^## ", md, re.M)))
                self.assertNotIn("](", html)
                self.assertNotIn("```", html)

    def test_local_targets_and_fragment_ids_work_from_file_urls(self):
        for path, page in self.pages.items():
            with self.subTest(page=path.name):
                self.assertIn("Star this repo", page.html.partition("</header>")[0])
                self.assertEqual(page.html.count("<h1>"), 1)
                self.assertEqual(len(page.ids), len(set(page.ids)))
            for tag, raw in page.references:
                with self.subTest(page=path.name, destination=raw):
                    url = urlsplit(raw)
                    self.assertFalse(url.path.lower().endswith(".md"))
                    if url.scheme:
                        self.assertEqual((tag, url.scheme), ("a", "https"))
                        match = re.fullmatch(
                            r"/pranman/Harness_v_Agents/(?:blob|tree)/(?:main|[a-f0-9]{40})/(.+)",
                            url.path,
                        )
                        if match:
                            self.assertTrue((ROOT / match[1]).exists())
                        continue
                    self.assertFalse(url.netloc or url.path.startswith("/"))
                    target = (path.parent / url.path).resolve() if url.path else path
                    self.assertTrue(target.is_relative_to(SITE) and target.is_file())
                    if url.fragment:
                        self.assertIn(url.fragment, Page(target).ids)

    def test_replication_distinguishes_verification_from_paid_calls(self):
        page = self.pages[GUIDE / "replicate.html"].html
        self.assertIn("check --seed 227642379478188", page)
        self.assertIn("test_matrix_totals.py", page)
        self.assertNotIn("--allow-paid", page)
        for report, section in [("methods", "a-new-paid-experiment"),
                                ("study", "plan-a-separate-live-pilot")]:
            self.assertIn(f'href="{report}.html#{section}"', page)
            html = self.pages[GUIDE / f"{report}.html"].html
            offline, paid = html.split(f'<h2 id="{section}">')
            self.assertNotIn("--allow-paid", offline)
            self.assertIn("--allow-paid", paid)
