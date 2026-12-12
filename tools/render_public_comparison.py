"""Refresh the offline Click section of Compare after python -m public_lab verify."""

from html import escape
import json
from pathlib import Path

if __package__:
    from .render_comparison import MODELS, relative_prices
else:
    from render_comparison import MODELS, relative_prices


ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "site/compare.html"
REPORT = ROOT / "results/public-click.json"
PINS = ROOT / "public_lab/pins.json"
PUBLIC = ("repro", "neighbors", "preserve")
HELD = ("correction", "preservation")
ARMS = ("agent", "harness")
REVISION = "29e4d264c8d77704a7e78812328d923aa4bae430"
RECORD = f"https://github.com/pranman/Harness_v_Agents/blob/{REVISION}"

# Only known labels and counts go into the page. The two patches that differ
# on the final grade are open for inspection alongside the worked example.
TASKS = {
    "wrapping": ("A line break in the middle of OPTIONS",
                 "A coloured heading made Click split a word that fitted on one line. "
                 "I tried colour codes in the indentation and in the text itself."),
    "activation": ("When “off” switched a flag on",
                   "Click read “off” as true. I also checked invalid text, defaults and what happens "
                   "when I set the option both in the environment and on the command line."),
    "switches": ("Two switches, one setting",
                 "I left out both switches. Click returned false even though I’d set the default "
                 "to true. Reordering the switches shouldn’t change the answer."),
    "maps": ("Two numbers in one string",
             "Click rejected “3 4” as a default for a point. I wanted the pair (3, 4). "
             "Some types use a colon to separate values and some inputs are already lists."),
    "cleanup": ("A resource missed the exception",
                "The command failed. The code cleaning up after it saw a normal exit. "
                "An inner resource can also handle the exception before the outer one sees it."),
    "variadic": ("An argument with no values",
                 "Click raised a TypeError when I gave an argument of variable length a default. "
                 "I also checked whether it left the last argument for the filename."),
    "source": ("Where did the value come from?",
               "By the time the command ran, Click knew it had used the default. "
               "The function converting that value had been told nothing about its source."),
    "callbacks": ("An internal value reached the caller",
                  "I left out an optional argument. The callback got Click’s internal marker "
                  "instead of None. I also checked edits and deletions the callback made."),
}


def usd(nanos):
    return "Unknown" if nanos is None else f"${nanos / 1e9:.6f}"


def overview(rows):
    lines = [
        '<table class="click-totals">',
        '<caption>Patches that passed every check, out of eight per model. The last column shows '
        'the harness cost for every $10 spent on the agent’s model calls.</caption>',
        '<thead><tr><th>Model</th><th>First try</th><th>Agent</th><th>Harness</th>'
        '<th>Per $10</th></tr></thead><tbody>',
    ]
    for row in rows:
        scaled = relative_prices(*(row[arm]["cost_nanos"] for arm in ARMS))
        lines.append(f'<tr><th scope="row">{row["model"]}</th><td>{row["first"]}/8</td>'
                     f'<td>{row["agent"]["solved"]}/8</td><td>{row["harness"]["solved"]}/8</td>'
                     f'<td>{scaled["harness"]}</td></tr>')
    costs = [None if any(row[arm]["cost_nanos"] is None for row in rows)
             else sum(row[arm]["cost_nanos"] for row in rows) for arm in ARMS]
    lines.extend([
        '</tbody></table>',
        f'<p class="click-cost">Running each approach separately, I’d estimate {usd(costs[0])} '
        f'for the agent and {usd(costs[1])} for the harness. That’s '
        f'{relative_prices(*costs)["harness"]} per $10 across these jobs.</p>',
    ])
    return lines


def accounting(report):
    lines = [
        '<details class="click-note"><summary>Which repairs did they have in common?</summary>',
        '<table class="click-pairs"><caption>Tickets that passed with both approaches, '
        'one of them or neither.</caption><thead><tr><th>Model</th><th>Both</th>'
        '<th>Agent only</th><th>Harness only</th><th>Neither</th></tr></thead><tbody>',
    ]
    for row in report["rows"]:
        cells = "".join(f'<td>{row["paired"][key]}</td>'
                        for key in ("both", "agent_only", "harness_only", "neither"))
        lines.append(f'<tr><th scope="row">{row["model"]}</th>{cells}</tr>')
    intervals = []
    for row in report["rows"]:
        low, high = row["paired"]["ci_pp"]
        intervals.append(f'{row["model"]} {low:g} to {high:g}')
    lines += [
        '</tbody></table>',
        '<p>One ticket moves a score by 12.5 percentage points. Resampling the eight pairs '
        'for each model gave these 95% bootstrap intervals for the harness score minus '
        'the agent score, in percentage points. ' + ' · '.join(intervals) + '.</p>',
        '<p>If the same tickets pass and fail both ways, every resample gives zero. '
        'That tells me very little about the next bug.</p></details>',
        '<details class="click-note"><summary>Calls, time and estimated cost</summary>',
        '<p>I counted the shared first reply in full for each approach, as if I’d run it '
        'on its own. Request time includes waiting. Local checks can queue behind each other.</p>',
        '<table class="click-spend"><caption>Totals for each approach. Times are in seconds.</caption>'
        '<thead><tr><th>Model</th><th>Calls</th><th>Requests</th><th>Tests</th><th>USD</th></tr></thead>',
    ]
    for row in report["rows"]:
        lines.append("<tbody>")
        for arm in ARMS:
            data = row[arm]
            lines.append(f'<tr><th scope="row">{row["model"]} <span>{arm.title()}</span></th>'
                         f'<td>{data["calls"]}</td><td>{data["request_ns"]/1e9:.2f}</td>'
                         f'<td>{data["test_ns"]/1e9:.2f}</td><td>{usd(data["cost_nanos"])}</td></tr>')
        lines.append("</tbody>")
    usage = report["evaluation"]
    practice = report["practice"]
    lines += [
        '</table>',
        f'<p>Counting each request once, the evaluation took {report["frozen"]["elapsed_ns"]/1e9:.2f} '
        f'seconds for {usage["calls"]} calls. The three models ran in parallel. '
        f'I recorded {usage["input_tokens"]:,} input tokens and {usage["output_tokens"]:,} output tokens. '
        f'Estimated model cost for those tokens was {usd(usage["metered_nanos"])}. '
        f'The {practice["calls"]} separate practice calls cost an estimated {usd(practice["cost_nanos"])}. '
        'I haven’t priced the local computation or my time.</p></details>',
    ]
    return lines


def outcome(masks, key, branch=None):
    if key is None:
        return '<td class="no-patch">No patch</td>'
    mask = masks[key]

    def score(groups, label):
        bits = [bit for group in groups for bit in mask[group]]
        style = "passed" if all(bits) else "missed"
        return f'<span class="{label} {style}">{sum(bits)}/{len(bits)}</span>'

    turns = ""
    if branch:
        turns = f'<small>Turn {branch["selected"]} of {len(branch["steps"])}</small>'
    return f'<td>{score(PUBLIC + HELD, "full")}{score(PUBLIC, "available")}{turns}</td>'


def cases(report, pins):
    lines = [
        '<h3>What happened on each bug?</h3>',
        '<p>Each fraction counts the calls to Click that worked. The turn number shows '
        'which draft I graded out of the attempts made. Public checks are the calls '
        'the models could test before submitting.</p>',
        '<div id="click-filter" hidden>',
        '<label>Model <select id="click-model"><option value="">All models</option>'
        + "".join(f'<option>{m}</option>' for m in MODELS) + '</select></label>',
        '<label><input type="checkbox" id="click-public"> Show public checks only</label>',
        '</div>',
        '<p id="click-scope" role="status">Showing all checks, including the calls I kept back.</p>',
        '<div id="click-cases">',
    ]
    paired = {(grade["task"], grade["model"]): (grade, pair)
              for grade, pair in zip(report["grades"], report["frozen"]["pairs"], strict=True)}
    if len(paired) != len(report["grades"]) or len(paired) != len(TASKS) * len(MODELS):
        raise ValueError("Expected every Click task and model exactly once")
    for task, (title, example) in TASKS.items():
        issue, pr = pins[task]["issue"], pins[task]["pr"]
        repo = "https://github.com/pallets/click"
        links = f'<a href="{repo}/issues/{issue}">Issue #{issue}</a> · ' if issue else ""
        links += f'<a href="{repo}/pull/{pr}">Upstream fix #{pr}</a>'
        opened = " open" if task == "wrapping" else ""
        lines += [
            f'<details id="click-{task}"{opened}><summary>{escape(title)}</summary>',
            f'<div class="click-case"><div><p>{escape(example)}</p><p>{links}</p></div>',
            f'<table aria-label="{escape(title)}"><thead><tr><th>Model</th><th>First try</th>'
            '<th>Agent</th><th>Harness</th></tr></thead><tbody>',
        ]
        for model in MODELS:
            grade, pair = paired[task, model]
            first = grade["agent"]["attempts"][:1]
            if ((pair["task"], pair["model"]) != (task, model)
                    or first != grade["harness"]["attempts"][:1]):
                raise ValueError("Unmatched Click grade or first attempt")
            cells = outcome(report["masks"], first[0] if first else None)
            cells += "".join(outcome(report["masks"], grade[arm]["selected"], pair[arm]) for arm in ARMS)
            lines.append(f'<tr data-click-model="{model}"><th scope="row">{model}</th>{cells}</tr>')
        lines.append('</tbody></table></div></details>')
    lines.append('</div>')
    return lines


def render(page, report, pins):
    rows = report["rows"]
    if tuple(r["model"] for r in rows) != MODELS or any(r["n"] != 8 for r in rows):
        raise ValueError("Expected eight assignments each for Luna, Terra and Sol")
    # The surrounding essay discusses specific outcomes from this completed
    # run. Revisit those examples and the pinned source before replacing it.
    if not report["complete"] or report["result_sha256"] != (
        "0a4cc119cef89b1153b82dfd0860b0617fae081fe1838085f813656124010b01"
    ):
        raise ValueError("Review the Click narrative against the new record")
    details = accounting(report) + cases(report, pins) + [
        f'<p class="source"><a href="{RECORD}/results/public-click.json">Saved results (JSON)</a> '
        f'<a href="{RECORD}/public_lab/registration.json">Settings fixed before the run</a> '
        f'<a href="{RECORD}/public_lab/PROTOCOL.md?plain=1">How I ran the comparison</a></p>'
    ]
    for name, content in (("click-results", overview(rows)), ("click-cases", details)):
        start, end = f"<!-- {name} -->", f"<!-- /{name} -->"
        if page.count(start) != 1 or page.count(end) != 1:
            raise ValueError(f"Missing or repeated {name} block")
        head, tail = page.split(start)
        block = "\n".join("        " + line for line in content)
        page = head + start + "\n" + block + "\n        " + end + tail.split(end)[1]
    return page


if __name__ == "__main__":
    page = PAGE.read_text(encoding="utf-8")
    updated = render(page, json.loads(REPORT.read_bytes()), json.loads(PINS.read_bytes()))
    PAGE.write_text(updated, encoding="utf-8", newline="\n")
