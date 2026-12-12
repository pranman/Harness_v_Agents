"""Static release checks that work without a browser or network."""

import re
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
