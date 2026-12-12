"""Static release checks that work without a browser or network."""

import re
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

SITE = Path(__file__).resolve().parents[1] / "site"


class Page(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.ids = []
        self.references = []
        self.steps = []
        self.feed(html)
        self.close()

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        if "data-step" in attrs:
            self.steps.append(attrs["data-step"])
        for name in ("src", "href"):
            if name in attrs:
                self.references.append((tag, attrs[name]))


def check_references(page):
    for tag, raw in page.references:
        url = urlsplit(raw)
        if tag == "a" and url.scheme == "https" and url.netloc == "github.com":
            continue
        if url.path:
            path = (SITE / url.path).resolve()
            if (url.scheme or url.netloc or url.path.startswith("/")
                    or not path.is_relative_to(SITE) or not path.is_file()):
                raise ValueError(raw)
        elif url.fragment not in page.ids:
            raise ValueError(raw)


class SiteTests(unittest.TestCase):
    def setUp(self):
        self.page = Page((SITE / "index.html").read_text(encoding="utf-8"))

    def test_assets_and_unique_anchors(self):
        self.assertEqual(len(self.page.ids), len(set(self.page.ids)))
        check_references(self.page)
        for css in SITE.glob("*.css"):
            for url in re.findall(r'url\(["\']?([^)"\']+)', css.read_text(encoding="utf-8")):
                check_references(Page(f'<link href="{url}">'))

    def test_broken_anchors_and_external_dependencies_fail(self):
        for broken in ('<a href="#missing">', '<script src="https://github.com/lib.js">',
                       '<img src="../README.md">', '<link href="/guide.css">'):
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                check_references(Page(broken))

    def test_walkthrough_in_reading_order(self):
        self.assertEqual(self.page.steps, ["Ticket", "Patch", "Grader", "Review", "Late branch"])

    def test_all_challenges_have_distinct_deep_links_and_commands(self):
        html = (SITE / "index.html").read_text(encoding="utf-8")
        chapters = re.findall(r'<details id="chapter-(\d+)".*?>(.*?)</details>', html, re.S)
        self.assertEqual([num for num, _ in chapters], [f"{n:02d}" for n in range(1, 15)])
        for num, brief in chapters:
            with self.subTest(chapter=num):
                self.assertEqual(re.findall(r"<code>python -m harness_lab (\d+)</code>", brief), [num])
                self.assertEqual(re.findall(r"/blob/main/chapters/(\d+)-[\w-]+/README\.md", brief), [num])
                self.assertIn('class="check"', brief)
                self.assertIn('class="fresh"', brief)
        self.assertIn("/blob/main/docs/BUILD_YOUR_OWN.md", html)


def check_release_links():
    """Check all linked repository paths against the checkout used for publication."""
    page = Page((SITE / "index.html").read_text(encoding="utf-8"))
    missing = []
    for tag, href in page.references:
        if tag != "a" or not href.startswith("https://"):
            continue
        path = urlsplit(href).path.removeprefix("/pranman/Harness_v_Agents")
        if not path:
            continue
        match = re.fullmatch(r"/(?:tree|blob)/(?:main|[0-9a-f]{40})/(.+)", path)
        if not match or not (SITE.parent / match[1]).exists():
            missing.append(href)
    if missing:
        raise SystemExit("Missing repository paths\n" + "\n".join(missing))
    print("Website repository links resolve in this checkout.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--release"]:
        check_release_links()
    else:
        unittest.main()
