"""Two starting views, identical read-only tools and a local rules baseline."""

from dataclasses import dataclass
import json
import re


@dataclass(frozen=True)
class Ticket:
    build: str
    log: tuple[str, ...]


@dataclass(frozen=True)
class Row:
    number: int
    build: str
    job: str
    status: str
    needs: str
    message: str

    def show(self):
        return f"{self.number} {self.build} {self.job} {self.status} {self.needs} {self.message}"


def rows(ticket):
    return [Row(i, *text.split(maxsplit=4)) for i, text in enumerate(ticket.log, 1)]


def upstream(index):
    """Stop at successful inputs. Preserve references to absent events in their consumers."""
    pending = ["publish@1"]
    seen = set()
    while pending:
        job = pending.pop()
        if job in seen:
            continue
        seen.add(job)
        row = index.get(job)
        if row and row.status == "ERROR" and row.needs != "-":
            pending.extend(row.needs.split(","))
    return seen


def starting_view(ticket, arm):
    build = [row for row in rows(ticket) if row.build == ticket.build]
    if arm == "A":
        successes = " ".join(row.job for row in build if row.status == "OK")
        lines = [row.show() for row in build if row.status == "ERROR"]
        return "\n".join([f"OK attempts: {successes}", *lines])
    if arm == "B":
        jobs = upstream({row.job: row for row in build})
        return "\n".join(row.show() for row in build if row.job in jobs)
    raise ValueError("Unknown starting view")


def lookup(ticket, query):
    """One optional literal search, named build or full log. Never run model code."""
    if not isinstance(query, str) or not 1 <= len(query) <= 64:
        raise ValueError("Invalid query")
    return "\n".join(row.show() for row in rows(ticket)
                     if query == "all" or (query == "build" and row.build == ticket.build)
                     or (query != "build" and query in row.show()))


INSTRUCTIONS = """Triage publish@1 in build {build}. Return JSON only.
Rows are: line build job@attempt status comma-separated-inputs-or-dash message.
Follow the EXACT input attempts of publish@1, recursively, only through ERRORs.
Stop at OK (may be listed separately). Ignore newer retries and unrelated failures.
If ANY required attempt has no row or OK listing, return {{"review":true}} only.
Otherwise find ALL upstream ERRORs with no failed inputs. Exclude downstream symptoms.
Classify each by message: invalid (schema, syntax or type), missing (absent input),
capacity (memory, disk or quota), timeout (deadline or stalled transfer).
Return {{"causes":[[123,"invalid"]]}} using actual line numbers. One pair per cause.
"""


def prompt(ticket, view, extra=None):
    text = INSTRUCTIONS.format(build=ticket.build)
    if extra is None:
        text += ('You can answer now or request one lookup as {"lookup":"build"} for this build,\n'
                 '"all" for every row or a literal substring up to 64 chars for matching rows.\n')
    else:
        text += "Give your final answer now.\n"
    text += view
    if extra is not None:
        text += "\nLookup results:\n" + extra
    return text


# Fixed English patterns. A new diagnostic may need a new pattern.
RULES = {
    "capacity": r"memory|disk|space left|allocat|quota|storage|oom|enospc|heap|capacity|inode",
    "timeout": r"timed out|timeout|deadline|stalled|time limit|too long|no progress|no bytes",
    "missing": r"not found|no such|missing|does not exist|absent|cannot find|unavailable|enoent",
    "invalid": r"duplicate|invalid|syntax|expected|type|parse|malformed|conflict|declared twice",
}


def local_rules(ticket):
    index = {row.job: row for row in rows(ticket) if row.build == ticket.build}
    jobs = upstream(index)
    if jobs - index.keys():
        return {"review": True}
    causes = []
    for job in sorted(jobs):
        row = index[job]
        if row.status == "OK":
            continue
        if row.needs != "-" and any(index[j].status == "ERROR" for j in row.needs.split(",")):
            continue
        label = next((key for key, pattern in RULES.items()
                      if re.search(pattern, row.message, re.I)), None)
        if label is None:
            return {"review": True}
        causes.append([row.number, label])
    return {"causes": causes}


def decode(text):
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("Duplicate keys")
        return obj

    try:
        obj = json.loads(text, object_pairs_hook=unique)
    except (ValueError, TypeError, RecursionError):
        return None
    return obj if isinstance(obj, dict) else None
