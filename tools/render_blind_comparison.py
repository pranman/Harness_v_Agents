"""Build Compare's self-authored test results after python -m tools.blind_practice verify."""

from hashlib import sha256
from html import escape
import json

if __package__:
    from .render_public_comparison import ARMS, MODELS, PAGE, PINS, ROOT, relative_prices, usd
else:
    from render_public_comparison import ARMS, MODELS, PAGE, PINS, ROOT, relative_prices, usd


REPORT = ROOT / "results/blind-click.json"
REVISION = "044912e51bd5b8db4918f8966aa756e672e77e40"
RESULT_HASH = "5c9bf16b1382d17ce1d327890852455b6539f5cdb8e14e9b3983904e52807b7c"
RECORD = f"https://github.com/pranman/Harness_v_Agents/blob/{REVISION}"

# The last two descriptions name the deliberate flaws in blind_lab/variants.py.
# They describe the versions used to test the tests, never a model's patch.
CASES = {
    "maps": (
        "A setting for two values",
        "A setting of “hello foo” should work like typing the two words after the option.",
        "Splitting on spaces fails when the option uses a colon instead.",
        "Splitting every string breaks a single value such as “two words”.",
    ),
    "switches": (
        "Two switches, one default",
        "Leaving out both switches turned off a setting I’d explicitly enabled by default.",
        "A later explicit default can’t override an earlier one.",
        "Click says a false value came from the default when I’d set it on the command line.",
    ),
    "cleanup": (
        "A failed transaction",
        "A transaction manager saw a normal exit after the command had thrown an exception.",
        "The exception disappears even when no resource asks to suppress it.",
        "Calling close() returns False in place of None.",
    ),
    "variadic": (
        "A missing filename",
        "An argument taking any number of filenames wouldn’t accept a default.",
        "Click forgets to call a function that supplies the default.",
        "A required argument can be left empty.",
    ),
    "source": (
        "The origin of an option",
        "A function converting a value couldn’t tell a default from a command-line option.",
        "A callback on a hidden parameter still can’t see where the value came from.",
        "A value set by an earlier callback gets overwritten.",
    ),
    "wrapping": (
        "Colour and line breaks",
        "Adding colour to help text made lines wrap too early.",
        "Cutting a long word counts invisible colour codes towards its width.",
        "A word at the start of a line gets cut even when splitting is disabled.",
    ),
    "activation": (
        "When false means true",
        "Setting DRY_RUN=false in the environment switched the option on.",
        "A flag that selects a string treats “no” as if I’d left the setting out.",
        "Click rejects “ ON ” in upper case.",
    ),
    "callbacks": (
        "Reading an omitted option",
        "A callback saw Click’s internal marker for missing values where it expected None.",
        "Click discards edits the callback made to the missing values.",
        "With all the inputs present, Click ignores the callback’s return value.",
    ),
}

MEASURES = {
    "clean": "Tests reproduced the bug",
    "solved": "Patch passed my checks",
    "joint": "Both, plus the model’s own tests",
    "partial": "Caught the incomplete fix",
    "regression": "Caught the regression",
}


def overview(scores, caption, css):
    groups = {arm: [s for s in scores if s["arm"] == arm] for arm in ARMS}
    lines = [
        f'<table class="{css}"><caption>{caption}</caption>'
        '<thead><tr><th>Outcome</th><th>Agent</th><th>Harness</th></tr></thead>',
        '<tbody>',
    ]
    for key, label in MEASURES.items():
        if key == "partial":
            lines.append('</tbody><tbody>')
        cells = "".join(f'<td>{sum(s[key] for s in group)}/{len(group)}</td>'
                        for group in groups.values())
        lines.append(f'<tr data-outcome="{key}"><th scope="row">{label}</th>{cells}</tr>')
    lines.append('</tbody></table>')
    return lines


def interrupted(branch, events):
    # Incomplete model output is still an attempt. A failed request can
    # also mean a transport failure, so the branch stop alone is ambiguous.
    if not branch["steps"] or branch["stop"] == "controller_stop":
        return True
    bill = events[branch["steps"][-1]["call"] - 1]["bill"]
    return bill["status"] not in ("returned", "incomplete", "invalid_text") or "cost_nanos" not in bill


def coverage(report):
    frozen = report["frozen"]
    dropped = {(b["model"], b["task"]) for b in frozen["branches"]
               if interrupted(b, frozen["events"])}
    kept = [s for s in report["scores"] if (s["model"], s["task"]) not in dropped]
    return overview(kept, f'{len(kept)//2} pairs without a failed request. I did this second '
                    'count after the run.', "self-subset")


def pairs(rows):
    lines = [
        '<details class="click-note"><summary>Where did Luna, Terra and Sol differ?</summary>',
        '<table class="self-models"><caption>Results out of eight. For each model I’ve shown '
        'what the calls would cost for every $10 spent on the agent.</caption>',
        '<thead><tr><th>Model</th><th>Tests</th><th>Fix</th><th>Both</th><th>Per $10</th></tr></thead>',
    ]
    for row in rows:
        prices = relative_prices(*(row[arm]["cost_nanos"] for arm in ARMS))
        lines.append('<tbody>')
        for arm in ARMS:
            cells = "".join(f'<td>{row[arm][key]}/8</td>' for key in ("clean", "solved", "joint"))
            lines.append(f'<tr><th scope="row">{row["model"]} <span>{arm.title()}</span></th>'
                         f'{cells}<td>{prices[arm]}</td></tr>')
        lines.append('</tbody>')
    lines += [
        '</table>',
        '<p>I paired the two attempts at each bug by the same model. The next tables divide '
        'those eight pairs according to which approach succeeded.</p>',
    ]
    for r in rows:
        lines += [
            f'<table class="self-pairs"><caption>{r["model"]} · Eight pairs</caption>',
            '<thead><tr><th>Outcome</th><th>Both</th><th>Agent only</th>'
            '<th>Harness only</th><th>Neither</th></tr></thead><tbody>',
        ]
        for key, label in MEASURES.items():
            pair = r["paired"][key]
            cells = "".join(f'<td>{pair[k]}</td>'
                            for k in ("both", "agent_only", "harness_only", "neither"))
            lines.append(f'<tr><th scope="row">{label}</th>{cells}</tr>')
        lines.append('</tbody></table>')
    lines += [
        '<p>One bug moves a model’s score by 12.5 percentage points. I resampled each model’s '
        'eight pairs to see how much the difference could vary. When the same bugs pass and fail '
        'both ways, every resample gives zero. That tells me very little about the next bug.</p>',
        '<table class="self-differences"><caption>Harness score minus agent score in percentage '
        'points, with 95% bootstrap intervals below.</caption><thead><tr><th>Outcome</th>'
        + "".join(f'<th>{r["model"]}</th>' for r in rows) + '</tr></thead><tbody>',
    ]
    for key, label in MEASURES.items():
        cells = ""
        for r in rows:
            pair = r["paired"][key]
            difference = 100 * (pair["harness_only"] - pair["agent_only"]) / 8
            low, high = pair["ci_pp"]
            cells += f'<td>{difference:g}<small>{low:g} to {high:g}</small></td>'
        lines.append(f'<tr><th scope="row">{label}</th>{cells}</tr>')
    lines.append('</tbody></table></details>')
    return lines


def accounting(report):
    rows = report["rows"]
    usage, practice = report["evaluation"], report["practice"]
    costs = [None if any(r[arm]["cost_nanos"] is None for r in rows)
             else sum(r[arm]["cost_nanos"] for r in rows) for arm in ARMS]
    if usage["unknown_calls"]:
        price = (f'I have usage figures for {usage["calls"] - usage["unknown_calls"]} of '
                 f'{usage["calls"]} model calls. Those cost an estimated {usd(usage["metered_nanos"])}. '
                 'I can’t compare the total cost of the two approaches.')
    else:
        price = (f'I estimate the model calls cost {usd(costs[0])} for the agent and '
                 f'{usd(costs[1])} for the harness. That’s {relative_prices(*costs)["harness"]} '
                 'on the harness for every $10 on the agent.')
    lines = [
        f'<p class="click-cost">{price}</p>',
        '<details class="click-note"><summary>Model calls, time and cost</summary>',
        '<table class="click-spend"><caption>Seconds spent waiting for model replies and '
        'running the model’s tests, including queueing. Jobs ran in parallel.</caption>',
        '<thead><tr><th>Model</th><th>Calls</th><th>Replies</th><th>Tests</th><th>USD</th></tr></thead>',
    ]
    for row in rows:
        lines.append('<tbody>')
        for arm in ARMS:
            data = row[arm]
            lines.append(f'<tr><th scope="row">{row["model"]} <span>{arm.title()}</span></th>'
                         f'<td>{data["calls"]}</td><td>{data["request_ns"]/1e9:.2f}</td>'
                         f'<td>{data["test_ns"]/1e9:.2f}</td><td>{usd(data["cost_nanos"])}</td></tr>')
        lines.append('</tbody>')
    lines += [
        '</table>',
        f'<p>The {usage["calls"]} calls took {report["frozen"]["elapsed_ns"]/1e9:.2f} seconds '
        f'of elapsed time including local testing. The usage figures cover {usage["input_tokens"]:,} '
        f'input tokens and {usage["output_tokens"]:,} output tokens. I’ve left out my time, the cost '
        'of local computation and the time spent grading after submission.</p>',
        f'<p>I made {practice["calls"]} separate calls for practice. Terra’s only request failed '
        'without a reply or usage figures. I don’t know whether I was charged for it. I counted '
        f'${practice["bound_nanos"]/1e9:.9f} against my budget for practice, including the full '
        'allowance for the failed request.</p></details>',
    ]
    return lines


def case_table(model, pair, events):
    def credit(score, key):
        if key in ("partial", "regression") and not score["clean"]:
            return "Ineligible"
        return "Yes" if score[key] else "No"

    def patch_count(branch, grade, preserved):
        if not branch["patch"]:
            return "No patch"
        checks = [row["passed"] for row in grade["checks"]
                  if (row["suite"] in ("preserve", "preservation")) == preserved]
        return f'{sum(checks)}/{len(checks)}'

    lines = [
        f'<div data-self-model="{model}"><table class="self-score"><caption>{model}</caption>',
        '<thead><tr><th>Outcome</th><th>Agent</th><th>Harness</th></tr></thead><tbody>',
    ]
    for key, label in (("clean", "Reproduced the bug"), ("partial", "Caught incomplete fix"),
                       ("regression", "Caught regression"), ("own_pass", "Passed own tests"),
                       ("fix", "Failing calls fixed"), ("keep", "Working calls preserved"),
                       ("joint", "Succeeded at both")):
        cells = ""
        for score, branch, grade in pair:
            if key in ("fix", "keep"):
                value = patch_count(branch, grade, key == "keep")
            elif key == "clean" and not branch["tests"]:
                value = "No tests"
            elif key == "own_pass" and not (branch["patch"] and branch["tests"]):
                value = "–"
            else:
                value = credit(score, key)
            cells += f'<td>{value}</td>'
        lines.append(f'<tr><th scope="row">{label}</th>{cells}</tr>')
    lines.append('</tbody></table>')
    for _, branch, _ in pair:
        if branch["stop"] in ("controller_stop", "failed_call"):
            arm = branch["arm"]
            if not branch["steps"]:
                reason = "This job didn’t start."
            elif branch["stop"] == "controller_stop":
                reason = "Collection stopped before this job finished."
            elif interrupted(branch, events):
                reason = f'The request on turn {len(branch["steps"])} failed.'
            else:
                reason = f'The reply on turn {len(branch["steps"])} was incomplete or unreadable.'
            if branch["tests"] or branch["patch"]:
                reason += f' I graded the work saved on turn {branch["selected"]}.'
            else:
                reason += ' There were no tests or changes to grade.'
            lines.append(f'<p class="self-stop"><strong>{arm.title()}</strong> · {reason}</p>')
    lines += [
        '<details class="self-runs"><summary>How did each test do?</summary>',
        '<p>Fail means an assertion failed. A dash means there was no result for that test. '
        'Upstream is Click’s own fix. Partial and regression are the two mistakes I introduced.</p>',
    ]
    for arm, (_, branch, grade) in zip(ARMS, pair, strict=True):
        lines.append(f'<p class="{arm}"><strong>{arm.title()}</strong></p>')
        if not branch["tests"]:
            lines.append('<p>No tests submitted.</p>')
            continue
        statuses = {"pass": "Pass", "assertion": "Fail", "error": "Error", "invalid": "Invalid"}
        runs = {version: {row["name"]: statuses[row["status"]] for row in tests}
                for version, tests in grade["tests"].items()}
        if not branch["patch"]:
            runs["submission"] = {}
        versions = ("base", "fixed", "submission", "partial", "regression")
        names = dict.fromkeys(name for version in versions for name in runs[version])
        lines.append('<table><thead><tr><th>Original</th><th>Upstream</th><th>Own fix</th>'
                     '<th>Partial</th><th>Regression</th></tr></thead>')
        for name in names:
            label = "Test suite" if name == "<suite>" else escape(name)
            cells = "".join(f'<td>{runs[version].get(name, "–")}</td>' for version in versions)
            lines.append(f'<tbody><tr><th colspan="5" scope="rowgroup">{label}</th></tr>'
                         f'<tr>{cells}</tr></tbody>')
        lines.append('</table>')
    lines.append('</details></div>')
    return lines


def inspector(report, pins):
    paired = {}
    for score, branch, grade in zip(report["scores"], report["frozen"]["branches"],
                                    report["grades"], strict=True):
        key = tuple(score[k] for k in ("task", "model", "arm"))
        if key in paired or key != (branch["task"], branch["model"], branch["arm"]):
            raise ValueError("Unexpected or duplicated Click assignment")
        paired[key] = (score, branch, grade)
    if set(paired) != {(t, m, a) for t in CASES for m in MODELS for a in ARMS}:
        raise ValueError("Expected all 24 pairs")

    lines = [
        '<div id="self-filter" hidden>',
        '<label>Bug <select id="self-bug">' + "".join(
            f'<option value="{task}">{escape(info[0])}</option>' for task, info in CASES.items()
        ) + '</select></label>',
        '<label>Model <select id="self-model">' + "".join(
            f'<option>{m}</option>' for m in MODELS
        ) + '</select></label></div>',
        '<div id="self-cases">',
    ]
    for task, (title, intro, partial, regression) in CASES.items():
        issue, pr = pins[task]["issue"], pins[task]["pr"]
        repo = "https://github.com/pallets/click"
        links = f'<a href="{repo}/issues/{issue}">Issue #{issue}</a> · ' if issue else ""
        links += f'<a href="{repo}/pull/{pr}">Upstream fix #{pr}</a>'
        opened = " open" if task == next(iter(CASES)) else ""
        lines += [
            f'<details data-self-task="{task}"{opened}><summary>{escape(title)}</summary>',
            '<div class="self-case">',
            f'<div><p>{escape(intro)}</p><p>{links}</p>',
            f'<dl><dt>Incomplete fix</dt><dd>{escape(partial)}</dd>',
            f'<dt>Regression</dt><dd>{escape(regression)}</dd></dl></div><div>',
        ]
        for model in MODELS:
            lines += case_table(model, [paired[task, model, arm] for arm in ARMS],
                                report["frozen"]["events"])
        lines.append('</div></div></details>')
    lines.append('</div>')
    return lines


def render(page, report, pins):
    # Pin the entire reviewed record, including test names, to the essay's examples.
    data = {k: v for k, v in report.items() if k != "result_sha256"}
    digest = sha256(json.dumps(data, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    if digest != RESULT_HASH or report["result_sha256"] != digest:
        raise ValueError("Review the narrative and links against this Click record")
    rows = report["rows"]
    blocks = {
        "self-outcomes": overview(report["scores"], "Eight bugs, three models. Each approach had "
                                  "the same 24 jobs.", "self-totals"),
        "self-coverage": coverage(report),
        "self-models": pairs(rows) + accounting(report),
        "self-inspector": inspector(report, pins),
        "self-sources": [
            f'<p class="source"><a href="{RECORD}/results/blind-click.json">Saved results (JSON)</a> '
            f'<a href="{RECORD}/docs/BLIND_CLICK.md?plain=1">Full report</a> '
            f'<a href="{RECORD}/blind_lab/PROTOCOL.md?plain=1">How I ran it</a> '
            f'<a href="{RECORD}/docs/BLIND_PRACTICE.md?plain=1">What changed after practice</a> '
            f'<a href="{RECORD}/blind_lab/reports.py">Bug reports</a> '
            f'<a href="{RECORD}/blind_lab/VARIANTS.md?plain=1">All 16 flawed repairs</a> '
            f'<a href="{RECORD}/blind_lab/registration.json">Settings fixed before the run</a></p>',
        ],
    }
    for name, lines in blocks.items():
        start, end = f"<!-- {name} -->", f"<!-- /{name} -->"
        if page.count(start) != 1 or page.count(end) != 1:
            raise ValueError(f"Missing or repeated {name} block")
        head, tail = page.split(start)
        block = "\n".join("        " + line for line in lines)
        page = head + start + "\n" + block + "\n        " + end + tail.split(end)[1]
    return page


if __name__ == "__main__":
    updated = render(PAGE.read_text(encoding="utf-8"), json.loads(REPORT.read_bytes()),
                     json.loads(PINS.read_bytes()))
    PAGE.write_text(updated, encoding="utf-8", newline="\n")
