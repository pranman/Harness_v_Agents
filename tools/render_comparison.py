"""Refresh the guide's static tables and interactive data from the published aggregate."""

from html import escape
import json
from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
REPORT = ROOT / "results/matrix.json"

# Keep editorial labels separate from the numeric export. Include only the
# bounded decision that the model actually made in this experiment.
TASKS = {
    "01": ("Data", "Payments migration", "Which calls can safely move from pence to pounds?"),
    "02": ("Debugging", "Checkout regression", "Which revision started charging for free delivery, and by how much?"),
    "03": ("Debugging", "Build logs", "Which upstream failures blocked the release?"),
    "04": ("Performance", "N+1 queries", "Which query plans stay within budget and return every order in the right order?"),
    "05": ("Quality", "Mutation testing", "What’s the smallest set of tests that catches four postage bugs?"),
    "06": ("Quality", "API compatibility", "Which callers would each proposed change break, and how?"),
    "07": ("Debugging", "Stock races", "Who gets the last items when two reservations overlap?"),
    "08": ("Performance", "Slow function", "Which filter is fastest once setup costs and duplicate rows count?"),
    "09": ("Data", "Interrupted migration", "After a restart and a retry, which receipts are still missing?"),
    "10": ("Data", "Reconciliation", "Which payments disagree, even if the grand totals match?"),
    "11": ("Quality", "Release rollback", "Which sites can keep the release, roll back safely or need a halt?"),
    "12": ("Quality", "Duplicate receipts", "Which messages can be sent, skipped as retries or rejected?"),
    "15": ("Debugging", "Click history", "Which commit changed each behaviour, and which merge brought it in?"),
}
MODELS = ("Luna", "Terra", "Sol")
FIELDS = ("exact", "correct_reviews", "failed", "calls", "unknown_calls", "cost_nanos", "recommended")


def relative_prices(agent, harness):
    """Use one agent dollar scale per pair. Round once, in integer cents."""
    if agent is None or agent <= 0 or harness is None or harness < 0:
        return {"agent": "Unknown", "harness": "Unknown"}
    cents, remainder = divmod(1000 * harness, agent)
    cents += 2 * remainder >= agent
    return {"agent": "$10.00", "harness": f"${cents // 100}.{cents % 100:02d}"}


def project(report):
    """Select a fixed set of display fields and require the entire paired sample."""
    if report["protocol"] != 1 or set(report["models"]) != set(MODELS):
        raise ValueError("Unknown study design")
    rows = {(r["chapter"], r["model"]): r for r in report["rows"]}
    if len(rows) != len(report["rows"]) or len(rows) != len(TASKS) * len(MODELS):
        raise ValueError("Incomplete comparisons")
    result = {}
    for chapter, (topic, name, question) in TASKS.items():
        n = 2 if chapter == "15" else 24
        task = dict(topic=topic, name=name, question=question, n=n, scores={})
        for model in MODELS:
            row = rows[chapter, model]
            baseline = row["baseline"]
            fixed = None if baseline is None else baseline["exact"]
            if (row["n"] != n or task.setdefault("fixed", fixed) != fixed
                    or task.setdefault("reviews", row["needs_review"]) != row["needs_review"]):
                raise ValueError("Incompatible cases or baseline")
            score = task["scores"][model] = {}
            for key in ("agent", "harness"):
                arm = score[key] = {k: row[key][k] for k in FIELDS}
                if bool(arm["unknown_calls"]) != (arm["cost_nanos"] is None):
                    raise ValueError("Incomplete costs must be withheld")
            score["relative"] = relative_prices(score["agent"]["cost_nanos"], score["harness"]["cost_nanos"])
            pair = row["paired"]
            score["pair"] = {k: pair[k] for k in ("both", "agent_only", "harness_only", "neither", "ci_pp")}
        result[chapter] = task
    return result


def bundle(tasks):
    # One record per line keeps any future differences reviewable.
    lines = [f'  "{key}": ' + json.dumps(task, ensure_ascii=False) for key, task in tasks.items()]
    return "// Generated from results/matrix.json by tools/render_comparison.py\nconst measurements = {\n" + ",\n".join(lines) + "\n};\n"


def reference(tasks):
    """Expose all scores, model costs and paired disagreements without a script."""
    lines = []
    for key, task in tasks.items():
        fixed = "" if task["fixed"] is None else f' · Fixed code {task["fixed"]}/{task["n"]}'
        lines.extend([
            f'        <h3><a href="workbench.html#chapter-{key}">{escape(task["name"])}</a></h3>',
            '        <table>',
            f'          <caption>{task["n"]} {"linked questions" if key == "15" else "cases"}{fixed}</caption>',
            '          <thead><tr><th>Model</th><th>Method</th><th>Right</th><th>Only</th>'
            '<th>Calls</th><th>Scaled</th><th>Run USD</th></tr></thead>',
        ])
        for model, score in task["scores"].items():
            lines.append(f'          <tbody id="{model.lower()}-{key}">')
            for arm in ("agent", "harness"):
                outcome = score[arm]
                cost = outcome["cost_nanos"]
                dollars = "Unknown" if cost is None else f"{cost / 1e9:.6f}"
                label = f'<th rowspan="2" scope="rowgroup">{model}</th>' if arm == "agent" else ""
                lines.append(f'            <tr>{label}<th scope="row">{arm.title()}</th>'
                             f'<td>{outcome["exact"]}</td><td>{score["pair"][arm + "_only"]}</td>'
                             f'<td>{outcome["calls"]}</td><td>{score["relative"][arm]}</td><td>{dollars}</td></tr>')
            lines.append('          </tbody>')
        lines.append('        </table>')
    return "\n".join(lines)


def render():
    tasks = project(json.loads(REPORT.read_text(encoding="utf-8")))
    page = SITE / "compare.html"
    html = page.read_text(encoding="utf-8")
    updated, count = re.subn(r"<!-- measurements -->.*?<!-- /measurements -->",
                             "<!-- measurements -->\n" + reference(tasks) + "\n        <!-- /measurements -->",
                             html, flags=re.S)
    if count != 1:
        raise ValueError("Missing table location")
    (SITE / "measurements.js").write_text(bundle(tasks), encoding="utf-8")
    page.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    render()
