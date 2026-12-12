"""Verify the offline reader with only the standard library."""

from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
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
        workbench = (SITE / "workbench.html").read_text(encoding="utf-8")
        paths = sorted((ROOT / "chapters").glob("*/README.md"))
        self.assertEqual(len(paths), 15)
        self.assertEqual([p.parent.name for p in paths], list(render_guide.LESSONS))
        sequence = ["index", *render_guide.LESSONS, "build"]
        for i, path in enumerate(paths, 1):
            slug = path.parent.name
            self.assertIn(f'href="{slug}.html"', index)
            chapter = self.pages[GUIDE / f"{slug}.html"].html
            title = re.search(r"<h1>(.*?)</h1>", chapter)[1]
            label = render_guide.LESSONS[slug]
            self.assertIn(f"<strong>{title}</strong><small>{label}</small>", index)
            self.assertIn(f"<strong>{label}</strong><span>{title}</span>", workbench)
            self.assertIn(f'rel="prev" href="{sequence[i-1]}.html"', chapter)
            self.assertIn(f'rel="next" href="{sequence[i+1]}.html"', chapter)
            if i not in (13, 14):
                self.assertIn(f'href="../compare.html#luna-{i:02d}"', chapter)
        assets = [path for path in package_site.ASSETS if path.startswith("guide/")]
        expected = [f"guide/{slug}.html" for slug in render_guide.SOURCES]
        self.assertCountEqual(assets, ["guide/index.html", "guide/reader.css",
                                       "guide/prompt.js", *expected])

    def test_prompt_and_worked_reply_are_available_without_scripts(self):
        html = self.pages[GUIDE / "build.html"].html
        self.assertIn('<script src="prompt.js" defer>', html)
        for kind in ("prompt", "reply"):
            blocks = re.findall(rf'<code class="language-{kind}">(.+?)</code>', html, re.S)
            self.assertEqual(len(blocks), 1)
        self.assertIn('href="build.html"', self.pages[GUIDE / "index.html"].html)
        intro = (SITE / "workbench.html").read_text(encoding="utf-8").split('id="chapters"')[0]
        self.assertIn('href="guide/build.html"', intro)

    def test_chapter_links_back_to_the_guide_use_its_name(self):
        for slug in render_guide.LESSONS:
            with self.subTest(chapter=slug):
                html = self.pages[GUIDE / f"{slug}.html"].html
                labels = re.findall(r'<a [^>]*href="index\.html"[^>]*>(.*?)</a>', html)
                self.assertIn("Guide", labels)
                for label in labels:
                    self.assertIn(label, ("Guide", "← Guide"))

    def test_published_supplier_example_and_extension(self):
        html = self.pages[GUIDE / "build.html"].html

        def blocks(language):
            return [unescape(text) for text in re.findall(
                rf'<code class="language-{language}">(.*?)</code>', html, re.S)]

        original, checks, more_cases, extended = blocks("python")
        expected, more_output = blocks("text")[:2]
        with tempfile.TemporaryDirectory() as folder:
            tool = Path(folder) / "rename_column.py"
            check = Path(folder) / "check.py"

            def run():
                return subprocess.run([sys.executable, "-B", "check.py"], cwd=folder,
                                      capture_output=True, text=True)

            tool.write_text(original, encoding="utf-8")
            check.write_text(checks, encoding="utf-8")
            first = run()
            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(first.stdout, expected)

            check.write_text(checks.replace("\n]", "\n" + more_cases + "]", 1), encoding="utf-8")
            failed = run()
            self.assertNotEqual(failed.returncode, 0)
            self.assertIn("FAIL ('sku', 'units')", failed.stderr)

            tool.write_text(extended, encoding="utf-8")
            last = run()
            self.assertEqual(last.returncode, 0, last.stderr)
            self.assertEqual(last.stdout, expected + more_output)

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

    def test_click_replay_distinguishes_saved_outcomes_and_execution(self):
        from public_lab import cases, runtime

        index = self.pages[GUIDE / "index.html"]
        page = self.pages[GUIDE / "replicate.html"]
        chapter = self.pages[GUIDE / "15-click.html"]
        self.assertIn(("a", "15-click.html#try-a-repair"), index.references)
        self.assertIn(("a", "replicate.html#click-repairs"), index.references)
        self.assertIn(("a", "replicate.html#click-setup"), chapter.references)
        self.assertIn(("a", "../compare.html#click-repairs"), page.references)
        self.assertIn("results/public-click.json", page.html)
        saved, execution = page.html.split('<h3 id="click-setup">')
        self.assertIn("python -m public_lab verify", saved)
        self.assertNotIn("public_lab rerun", saved)
        for cmd in (f"pip install wasmtime=={runtime.WASMTIME}", "public_lab.runtime --fetch",
                    "public_lab.cases --fetch", "public_lab.cases --check", "public_lab rerun"):
            self.assertIn("python -m " + cmd, execution)

        suites = [cases.INPUTS[t] for t in cases.task_ids()]
        fixed = sum(sum(map(len, task.values())) for task in suites)
        base = sum(len(task["preserve"]) + len(task["preservation"]) for task in suites)
        self.assertIn(f"passed {base} checks and failed {fixed - base}", execution)
        self.assertIn(f"passed all {fixed}", execution)
        self.assertIn(f'{sum(len(t["correction"]) for t in suites)} examples of the bugs', execution)
        self.assertIn(f'{sum(len(t["preservation"]) for t in suites)} examples of working', execution)
        maps = cases.INPUTS["maps"]
        self.assertIn("maps " + str(dict(base=len(maps["preserve"]) + len(maps["preservation"]),
                                         fixed=sum(map(len, maps.values())))), unescape(execution))
        self.assertIn("maps/neighbors/3", chapter.html)
        self.assertIn("left:right", chapter.html)

    def test_click_authored_tests_have_a_separate_replay_and_example(self):
        from public_lab import runtime

        index = self.pages[GUIDE / "index.html"]
        page = self.pages[GUIDE / "replicate.html"]
        chapter = self.pages[GUIDE / "15-click.html"]
        for source in (index, chapter):
            self.assertIn(("a", "replicate.html#self-tests"), source.references)
        self.assertIn(("a", "replicate.html#self-tests-setup"), chapter.references)
        self.assertIn(("a", "15-click.html#self-tests"), page.references)
        self.assertIn(("a", "../compare.html#self-tests"), page.references)
        block = page.html.split('<h2 id="self-tests">')[1].split("<h2 ")[0]
        archive, rerun = block.split('<h3 id="self-tests-setup">')
        self.assertIn("results/blind-click.json", archive)
        self.assertIn("python -m tools.blind_practice verify", archive)
        self.assertNotIn("tools.blind_practice rerun", archive)
        self.assertIn("/issues/111#issuecomment-7653404532", archive)
        self.assertIn("/issues/111#issuecomment-7654210042", archive)
        self.assertIn("Terra’s only request", archive)
        for key in ("clean", "solved", "joint", "partial", "regression"):
            self.assertIn(f"<code>{key}</code>", archive)
        for cmd in (f"pip install wasmtime=={runtime.WASMTIME}", "public_lab.runtime --fetch",
                    "blind_lab.repository --fetch", "blind_lab.repository --repo ../click",
                    "tools.blind_practice rerun"):
            self.assertIn("python -m " + cmd, rerun)
        example = unescape(chapter.html.split('<a id="self-tests"></a>')[1])
        self.assertIn('pack.grade("maps", tests, [])', example)
        self.assertIn("base ['assertion', 'pass']", example)
        self.assertIn("regression ['pass', 'assertion']", example)

    def test_click_authored_test_coverage_matches_saved_work(self):
        report = json.loads((ROOT / "results/blind-click.json").read_bytes())
        page = self.pages[GUIDE / "replicate.html"].html
        block = page.split('<h2 id="self-tests">')[1].split("<h2 ")[0]
        self.assertIn(f'<code>complete {report["complete"]}</code>', block)
        events = report["frozen"]["events"]
        self.assertIn(f"Of {len(events)} requests", block)
        statuses = [e["bill"]["status"] for e in events]
        self.assertEqual((statuses.count("provider_error"), statuses.count("incomplete")), (6, 2))
        self.assertIn("six ended in provider errors and two returned incomplete replies", block)
        work = [(bool(b["tests"]), bool(b["patch"])) for b in report["frozen"]["branches"]]
        self.assertIn(f"All {len(work)} attempts count", block)
        self.assertIn(f'both tests and a patch for {work.count((True, True))}', block)
        self.assertEqual((work.count((True, False)), work.count((False, False))), (3, 6))
        self.assertIn("tests alone for three and neither for six", block)

    def test_click_extra_example_uses_the_final_selections(self):
        from harness_lab.matrix.trial import digest

        result = json.loads((ROOT / "results/public-click.json").read_bytes())
        pairs = [p for p in result["frozen"]["pairs"] if p["task"] == "maps"]
        self.assertEqual([p["model"] for p in pairs], ["Luna", "Terra", "Sol"])
        selected = set()
        for pair in pairs:
            for arm in ("agent", "harness"):
                self.assertEqual(pair[arm]["selected"], 1)
                edits = pair[arm]["steps"][0]["candidate"]
                key = digest(["maps", edits])
                selected.add(key)
                mask = result["masks"][key]
                self.assertEqual(len(mask["preservation"]), 6)
                self.assertEqual([hit for checks in mask.values() for hit in checks], [1] * 19)
        self.assertEqual(len(selected), 3)
        chapter = self.pages[GUIDE / "15-click.html"].html
        self.assertIn("A call I tried after scoring the repairs", chapter)
        self.assertIn("all 19 checks on this ticket", chapter)
