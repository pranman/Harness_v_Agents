"""Apply fixed candidates twice, then independently grade their saved outputs."""

from dataclasses import asdict

from harness_lab.payments.check import check
from harness_lab.payments.migrate import migrate


def apply_twice(arm, program, source):
    if arm == "D":
        changed = migrate(source)
        after = changed.source
        second = migrate(after).source
        reviews = [asdict(r) for r in changed.reviews]
    elif program is None:
        after = second = source
        reviews = []
    else:
        after, reviews = program.apply(source)
        second = program.apply(after)[0]
    return dict(before=source, after=after, second=second, reviews=reviews)


def grade(patch):
    verdict = check(patch["before"], patch["after"], patch["second"])
    expected = {r.line for r in verdict.reviews}
    flagged = {r["line"] for r in patch["reviews"] if r["reason"]}
    return dict(**asdict(verdict), missing_reviews=len(expected - flagged),
                unnecessary_reviews=len(flagged - expected))


def classify(grades, no_program):
    # A referral must never mask a changed payment.
    if any(g["unsafe"] for g in grades):
        return "unsafe"
    if no_program or any(g["errors"] or g["missing_reviews"] for g in grades):
        return "failure"
    if any(g["reviews"] or g["unnecessary_reviews"] for g in grades):
        return "review"
    return "automatic"
