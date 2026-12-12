"""Static release checks that work without a browser or network."""

import re
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree import ElementTree

SITE = Path(__file__).resolve().parents[1] / "site"


EXTERNAL_SOURCES = {
    "github.com", "deepmind.google", "storage.googleapis.com", "arxiv.org", "www.anthropic.com",
}


def read_page(name):
    return (SITE / name).read_text(encoding="utf-8")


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
        if tag == "a" and url.scheme == "https" and url.netloc in EXTERNAL_SOURCES:
            continue
        if url.path:
            path = (SITE / url.path).resolve()
            if (url.scheme or url.netloc or url.path.startswith("/")
                    or not path.is_relative_to(SITE) or not path.is_file()):
                raise ValueError(raw)
            if url.fragment and url.fragment not in Page(read_page(path)).ids:
                raise ValueError(raw)
        elif url.fragment not in page.ids:
            raise ValueError(raw)


class SiteTests(unittest.TestCase):
    def setUp(self):
        self.pages = {p.name: Page(read_page(p)) for p in SITE.glob("*.html")}

    def test_assets_and_unique_anchors(self):
        for name, page in self.pages.items():
            with self.subTest(name=name):
                self.assertEqual(len(page.ids), len(set(page.ids)))
                self.assertEqual(read_page(name).count("<h1>"), 1)
                check_references(page)
        for css in SITE.glob("*.css"):
            for url in re.findall(r'url\(["\']?([^)"\']+)', css.read_text(encoding="utf-8")):
                check_references(Page(f'<link href="{url}">'))

    def test_broken_anchors_and_external_dependencies_fail(self):
        for broken in ('<a href="#missing">', '<a href="costs.html#missing">',
                       '<script src="https://github.com/lib.js">',
                       '<img src="../README.md">', '<link href="/guide.css">'):
            with self.subTest(broken=broken), self.assertRaises(ValueError):
                check_references(Page(broken))

    def test_reading_path_stays_in_the_guide(self):
        for path in SITE.rglob("*.html"):
            with self.subTest(page=path.name):
                page = read_page(path)
                self.assertNotRegex(page, r'href="[^"]*\.md(?:#|")')
                header = page.split("<header>")[1].split("</header>")[0]
                self.assertIn('class="star" href="https://github.com/pranman/Harness_v_Agents"', header)
                self.assertIn("Star this repo", header)
                routes = re.findall(r'<a href="(?:\.\./)?([a-z]+\.html)"', header)
                self.assertEqual(routes, ["index.html", "compare.html", "research.html", "workbench.html"])

    def test_old_bookmarks_have_navigable_fallbacks(self):
        for slug, fragments in {
            "review": ["walkthrough"],
            "results": ["results", "approaches"],
            "evidence": ["evidence"],
            "costs": ["costs"],
            "workbench": ["challenges", "plan"] + [f"chapter-{n:02d}" for n in range(1, 15)],
        }.items():
            for key in fragments:
                self.assertIn(f'id="{key}" href="{slug}.html#{key}"', read_page("index.html"))

    def test_payment_lines_each_represent_six_assignments(self):
        figure = ElementTree.parse(SITE / "paths.svg")
        self.assertEqual(len(figure.findall(".//{*}use")), 2)
        strokes = figure.findall(".//{*}path")
        self.assertEqual(len(strokes) * 6, 48)
        self.assertEqual(sum(p.get("stroke") == "currentColor" for p in strokes), 1)
        self.assertIn("Each line represents six assignments", read_page("results.html"))

    def test_research_links_lead_to_the_primary_sources(self):
        links = {urlsplit(url).path for tag, url in self.pages["research.html"].references if tag == "a"}
        for paper in ("2506.13131", "2402.01145", "2209.07753", "2305.17126",
                      "2605.05485", "2610.32131", "2610.04433"):
            self.assertTrue({f"/pdf/{paper}", f"/abs/{paper}"} & links, paper)
        self.assertIn("/research/building-effective-agents", links)
        self.assertTrue(any(path.endswith("/AlphaEvolve.pdf") for path in links))

    def test_click_replay_matches_the_published_checks(self):
        from harness_lab._click_history import START, END, REPAIR

        chapter = (SITE.parent / "chapters/15-click/README.md").read_text(encoding="utf-8")
        case = read_page("case.html")
        for revision in (START, END, REPAIR):
            with self.subTest(revision=revision):
                summary = re.search(rf'<details id="pin-{revision[:7]}">(.*?)</details>', case, re.S)[1]
                self.assertIn(f"/commit/{revision}", summary)
                file_row = next(line for line in chapter.splitlines() if revision in line and line.startswith("|"))
                _, rev, output, err, status, prompt, _ = file_row.replace("`", "").split("|")
                label = "Input repair" if revision == REPAIR else rev.split("]")[0].strip("[ ")
                flag_row = next(line for line in chapter.splitlines()
                                if line.startswith(f"| {label} | False |"))
                flag = flag_row.split("|")[3].strip(" *")
                actual = re.findall(r"<dd>(.*?)</dd>", summary)
                self.assertEqual([re.sub(r"<.*?>", "", v) for v in actual],
                                 [value.strip() for value in (output, err, status, prompt, flag)])
        self.assertIn("/issues/2939", case)
        self.assertIn("/issues/2897", case)
        self.assertIn("/pull/2940", case)
        self.assertIn("python -m harness_lab 15", case)

    def test_walkthrough_in_reading_order(self):
        self.assertEqual(self.pages["review.html"].steps, ["Ticket", "Patch", "Grader", "Review", "Late branch"])

    def test_all_challenges_have_distinct_deep_links_and_commands(self):
        html = read_page("workbench.html")
        chapters = re.findall(r'<details id="chapter-(\d+)".*?>(.*?)</details>', html, re.S)
        numbers = sorted(p.name[:2] for p in (SITE.parent / "chapters").glob("[0-9][0-9]-*"))
        self.assertEqual([num for num, _ in chapters], numbers)
        for num, brief in chapters:
            with self.subTest(chapter=num):
                self.assertEqual(re.findall(r"<code>python -m harness_lab (\d+)</code>", brief), [num])
                self.assertEqual(re.findall(r"guide/(\d+)-[\w-]+\.html", brief), [num])
                self.assertIn('class="check"', brief)
                self.assertIn('class="fresh"', brief)
        self.assertIn("guide/build.html", html)


def check_release_links():
    """Check all linked repository paths against the checkout used for publication."""
    pages = [Page(read_page(p)) for p in SITE.glob("*.html")]
    missing = []
    for tag, href in (pair for page in pages for pair in page.references):
        if tag != "a" or not href.startswith("https://github.com/pranman/Harness_v_Agents"):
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
