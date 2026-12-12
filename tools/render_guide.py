"""Build the checked-in reader pages from an explicit list of public sources.

Maintainers only: install Markdown==3.8, run python tools/render_guide.py,
then verify with python tools/render_guide.py --check. Readers and the
offline exercises do not use this build tool.
"""

import argparse
from html import escape
from pathlib import Path
import re
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "site/guide"
REPO = "https://github.com/pranman/Harness_v_Agents"

LESSONS = {
    "01-payments": "Payments migration",
    "02-regression": "Git history",
    "03-build-logs": "Build logs",
    "04-queries": "Database queries",
    "05-mutation": "Mutation testing",
    "06-api": "API compatibility",
    "07-intermittent": "Intermittent bugs",
    "08-performance": "Performance",
    "09-migration": "Restartable migrations",
    "10-reconciliation": "Reconciliation",
    "11-deployment": "Release rollback",
    "12-recurrence": "Recurring defects",
    "13-economics": "Economics",
    "14-judgement": "Human judgement",
    "15-click": "Click release history",
}
SOURCES = {
    **{slug: f"chapters/{slug}/README.md" for slug in LESSONS},
    "contract": "chapters/01-payments/contract.md",
    "build": "docs/BUILD_YOUR_OWN.md",
    "replicate": "tools/guide/replicate.md",
    "methods": "docs/MATRIX.md",
    "study": "docs/STUDY.md",
    "build-logs": "docs/BUILD_LOGS.md",
    "build-confirmation": "docs/BUILD_CONFIRMATION.md",
    "research": "docs/RESEARCH.md",
    "contributing": "CONTRIBUTING.md",
}
ROUTES = {path: f"{slug}.html" for slug, path in SOURCES.items()}
ROUTES.update({"README.md": "index.html", "docs/PRD.md": "replicate.html#r8"})

HEADER = """<a class="skip" href="#main">Skip to content</a>
<header>
  <div class="wrap mast">
    <a class="brand" href="../index.html"><img src="../mark.svg" alt="" width="42" height="36">Harness v Agents</a>
    <button type="button" id="menu" aria-expanded="false" aria-controls="navigation" hidden>Menu</button>
    <nav id="navigation" aria-label="Main">
      <a href="../index.html">Essay</a>
      <a href="../compare.html">Compare</a>
      <a href="index.html" data-guide aria-current="{current}">Guide</a>
      <a href="../workbench.html">Workbench</a>
    </nav>
    <a class="star" href="{repo}"><span aria-hidden="true">☆</span> Star this repo</a>
  </div>
</header>"""

FOOTER = """<footer class="wrap">
  <a href="../index.html"><img src="../mark.svg" alt="" width="30" height="26">Harness v Agents</a>
  <a href="../confirmation.html">Experiments</a>
  <a href="../case.html">Click</a>
  <a href="../costs.html">Costs</a>
  <a href="../research.html">Research</a>
  <a href="replicate.html"{current}>Replicate</a>
  <a href="#top">Top ↑</a>
  <p class="credit">
    <span>By Pranay Manocha</span>
    <a href="https://www.linkedin.com/in/pranay/">LinkedIn</a>
    <a href="https://github.com/pranman">GitHub</a>
  </p>
</footer>"""


def page(slug, title, body, *, script=None):
    extra = f'\n  <script src="{script}" defer></script>' if script else ""
    header = HEADER.format(repo=REPO, current="page" if slug == "index" else "location")
    footer = FOOTER.format(current=' aria-current="page"' if slug == "replicate" else "")
    return f"""<!doctype html>
<!-- Generated with tools/render_guide.py. Edit the source and regenerate. -->
<html lang="en-GB">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)} · Harness v Agents</title>
  <link rel="icon" href="../mark.svg">
  <link rel="stylesheet" href="../guide.css">
  <link rel="stylesheet" href="reader.css">
  <script src="../navigation.js" defer></script>{extra}
</head>
<body id="top">
{header}
<main class="wrap reader" id="main">
{body}
</main>
{footer}
</body>
</html>
"""


def destination(source, link):
    url = urlsplit(link)
    if url.scheme == "https" or link.startswith("#"):
        return link
    path = (source.parent / url.path).resolve().relative_to(ROOT).as_posix()
    if path in ROUTES:
        target = ROUTES[path]
    elif path.startswith("site/"):
        target = "../" + path.removeprefix("site/")
    elif path.split("/")[0] in {"harness_lab", "tests", "tools", "results"}:
        location = ROOT / path
        if not location.is_dir() and location.suffix not in {".py", ".json"}:
            raise ValueError(f"Unsupported public target in {source}: {link}")
        kind = "tree" if location.is_dir() else "blob"
        target = f"{REPO}/{kind}/main/{path}"
    else:
        raise ValueError(f"Unmapped link in {source}: {link}")
    return target + (f"#{url.fragment}" if url.fragment else "")


def render(source, text):
    import markdown

    # Markdown inside the worked solution should render, even with scripts off.
    text = re.sub(r"^<details\b", '<details markdown="1"', text, flags=re.M)
    md = markdown.Markdown(extensions=["extra", "toc"])
    html = md.convert(text)
    html = re.sub(r'<a href="([^"]+)"',
                  lambda m: f'<a href="{destination(source, m[1])}"', html)
    html = html.replace("<pre>", '<pre tabindex="0">')
    html = html.replace("<table>", '<div class="reader-table" tabindex="0"><table>')
    html = html.replace("</table>", "</table></div>")
    return html, md.toc_tokens


def index(titles):
    items = "".join(
        f'<li><a href="{slug}.html"><span>{slug[:2]}</span>'
        f'<strong>{escape(titles[slug])}</strong><small>{label}</small></a></li>\n'
        for slug, label in LESSONS.items()
    )
    return page("index", "Guide", f"""<h1>Guide</h1>
<p class="reader-lead">I’ve put together 15 examples you can run locally.
In one, the checkout charges a customer £12.99 twice. In another, an order goes missing
from a settlement even though the number of rows and the total both agree.</p>
<p class="reader-lead">I’ve also written <a href="build.html">a prompt for Codex or Claude Code</a>
for a job you’d like to try in your own repo. The example I’ve used is a supplier’s price list.</p>
<p class="reader-links"><a href="replicate.html">Get the code</a>
<a href="../workbench.html">Find an example by topic</a></p>
<ol class="chapter-list" role="list">
{items}</ol>
<h2>How I ran the experiments</h2>
<p class="reader-lead">I gave three models eight bugs from Click’s history.
You can <a href="15-click.html#try-a-repair">try a repair that misses a case</a>
or <a href="replicate.html#click-repairs">run the saved patches yourself</a>.
I tried the same bugs again and <a href="replicate.html#self-tests">let the models write their own tests</a>.</p>
<p class="reader-lead">I’ve described what I gave the agent and how I checked its answers
in the <a href="methods.html">three-model comparison</a>. I’ve included the earlier
<a href="build-logs.html">trial with 48 build logs</a>, the <a href="build-confirmation.html">follow-up
with another 60</a> and the <a href="study.html">payments pilot</a>.
The <a href="replicate.html">offline checks</a> use the figures I’ve published.</p>
<p class="reader-links"><a href="research.html">The research behind the examples</a>
<a href="contributing.html">Contribute a change</a></p>""")


def chapter_nav(slug):
    sequence = ["index", *LESSONS, "build"]
    labels = {"index": "Guide", **LESSONS, "build": "Build your own tool"}
    i = sequence.index(slug)
    previous, following = sequence[i - 1], sequence[i + 1]
    return f"""<nav class="turn-page" aria-label="Chapter navigation">
  <a rel="prev" href="{previous}.html">← {labels[previous]}</a>
  <a rel="next" href="{following}.html">{labels[following]} →</a>
</nav>"""


def article(slug, title, text):
    html, sections = render(ROOT / SOURCES[slug], text)
    trail = '<a href="index.html">Guide</a>'
    if slug in LESSONS:
        trail += f' <span>Chapter {slug[:2]} · {LESSONS[slug]}</span>'
        trail += ' <a href="replicate.html#get-the-examples">Get the code</a>'
        if slug == "13-economics":
            trail += ' <a href="../costs.html">Vary the costs</a>'
        elif slug == "14-judgement":
            trail += ' <a href="../workbench.html#chapter-14">Try the duplicate payment example</a>'
        else:
            trail += f' <a href="../compare.html#luna-{slug[:2]}">Compare this task</a>'
        after = chapter_nav(slug)
    else:
        if slug != "replicate":
            trail += ' <a href="replicate.html">Replicate</a>'
        after = ('<p class="reader-links"><a href="../compare.html">Compare</a>'
                 '<a href="../workbench.html">Workbench</a></p>')
    contents = ""
    if len(sections) >= 4:
        links = "".join(f'<li><a href="#{s["id"]}">{s["name"]}</a></li>' for s in sections)
        contents = (f'<details class="reader-toc"><summary>On this page</summary>'
                    f'<ul>{links}</ul></details>')
    return page(slug, title, f"""<div class="reader-links">{trail}</div>
<article class="lesson">
<h1>{escape(title)}</h1>
{contents}
{html}
</article>
{after}""", script="prompt.js" if slug == "build" else None)


def pages():
    titles = {}
    for slug, path in SOURCES.items():
        text = (ROOT / path).read_text(encoding="utf-8")
        heading, body = text.split("\n", 1)
        title = heading.removeprefix("# ").removeprefix(f"{slug[:2]} · ")
        titles[slug] = title
        yield slug, article(slug, title, body)
    yield "index", index(titles)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true", help="report stale pages without writing")
    args = cli.parse_args()
    if not args.check:
        OUTPUT.mkdir(exist_ok=True)
    stale = []
    for slug, html in pages():
        path = OUTPUT / f"{slug}.html"
        if args.check:
            if not path.exists() or html != path.read_text(encoding="utf-8"):
                stale.append(path.name)
        else:
            path.write_text(html, encoding="utf-8", newline="\n")
    if stale:
        cli.error("Regenerate " + ", ".join(stale))


if __name__ == "__main__":
    main()
