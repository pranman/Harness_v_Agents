"""Issue #111. Apply the disclosed practice exception to this exact trial only."""

import json
import sys
from unittest.mock import patch

from blind_lab import __main__ as runner
from blind_lab import meter, record, trial
from harness_lab.matrix.trial import digest, read

REGISTRATION = "030306045dd70b967e687bbc8e6c5f8562b7af54767eb1bb1a862617c3c01954"
PRACTICE = "9cc501a3b5d7e85c6c95961d7407376016579ce58bd977d97c8aabc8e3767a1a"
BOUND = 2_999_605_125
ORIGINAL_REPLAY = record.replay


def exercise_terra(job):
    """Synthetic Responses message. Neither the fixture nor its usage enters the study."""
    tests = """import click
from click.testing import CliRunner

@click.command(context_settings={"help_option_names": ["-h", "--help"]})
@click.option("-h", "host")
@click.argument("target")
def cli(host, target):
    click.echo(target)

def test_hint():
    assert "cli --help" in CliRunner().invoke(cli, []).output

def test_host():
    assert CliRunner().invoke(cli, ["-h", "home", "ok"]).output.strip() == "ok"
"""
    edit = ("                command=self.ctx.command_path, "
            "option=self.ctx.command.get_help_option(self.ctx).opts[0]")
    action = dict(tests=tests, patch=[["src/click/exceptions.py", 82, 82, edit]], submit="if_pass")

    def mock_request(job, turn, text):
        reply = dict(model=meter.MODELS["Terra"], service_tier="default", reasoning={"effort": "low"},
                     usage=dict(input_tokens=1, output_tokens=1,
                                input_tokens_details=dict(cached_tokens=0, cache_write_tokens=0),
                                output_tokens_details=dict(reasoning_tokens=0)),
                     status="completed", output=[dict(type="message", content=[
                         dict(type="output_text", text=trial.compact(action))])])
        bill = dict(number=turn)
        parsed = trial.parse(meter.client.decode(job["model"], reply, bill))
        if turn != 1 or parsed != action:
            raise ValueError("Synthetic Terra response did not parse")
        return dict(bill=bill, action=parsed)

    result = trial.solve(job, mock_request, trial.run_tests)
    if not (result["locked"] == result["selected"] == 1 and result["stop"] == "passed_own_tests"
            and len(result["runs"]) == 2):
        raise ValueError("Synthetic harness check failed")


def check_exception(phase):
    """Keep all stop, accounting and guest requirements. Waive one missing live action."""
    bills = [event["bill"] for event in phase["events"]]
    terra = dict(number=1, model="Terra", status="provider_error", bound_nanos=meter.reserve("Terra"))
    if (phase["stop"] is not None or bills[0] != terra or phase["events"][0]["action"] is not None
            or any(bill["status"] != "returned" for bill in bills[1:])
            or meter.audit(phase) != BOUND):
        raise ValueError("Unexpected practice stop, failure or spending")
    luna, terra, sol = phase["branches"]
    if (len(terra["steps"]) != 1 or terra["stop"] != "failed_call"
            or not any(step["base"] for step in luna["steps"])
            or not any(step["patched"] for step in luna["steps"])
            or not any(step["base"] and step["patched"] for step in sol["steps"])):
        raise ValueError("Unexpected practice coverage")


def replay(phase, reg, *, practice=False, full=False, prior=0, executor=None):
    if not practice:
        return ORIGINAL_REPLAY(phase, reg, full=full, prior=prior, executor=executor)
    if prior or digest(reg) != REGISTRATION or digest(phase) != PRACTICE:
        raise ValueError("This exception is only for the original #111 practice")
    try:
        ORIGINAL_REPLAY(phase, reg, practice=True, full=full, executor=executor)
    except ValueError as error:
        # This particular check follows the complete journal and decision replay.
        if str(error) != "Practice did not exercise all model formats":
            raise
    else:
        raise ValueError("Expected the original practice rejection")
    check_exception(phase)
    if full:
        exercise_terra(reg["practice"][1])
    print("Original practice failed the Terra format gate. Applying the #111 exception.",
          "Practice bound in nanodollars", BOUND, flush=True)
    return BOUND


def check_private():
    private = meter.PRIVATE
    if meter.PUBLIC.exists() or any((private / name).exists() for name in
                                    ("ledger.jsonl", "attempts.jsonl", "frozen.json", meter.PUBLIC.name)):
        raise ValueError("Scored collection already started or retired")
    phase = read(private / "practice.json")

    def lines(name):
        return [json.loads(line) for line in (private / name).read_text("utf-8").splitlines()]

    attempts = sorted(lines("practice-attempts.jsonl"), key=lambda e: e["bill"]["number"])
    if lines("practice-ledger.jsonl") != phase["journal"] or attempts != phase["events"]:
        raise ValueError("Practice journal mismatch")
    return phase


def main():
    if sys.argv[1:] == ["preflight"]:
        replay(check_private(), record.check(full=True), practice=True, full=True)
        print("Offline replay and synthetic Terra harness check passed")
        return
    if sys.argv[1:2] == ["live"]:
        check_private()
    elif sys.argv[1:] not in (["grade"], ["verify"], ["rerun"]):
        raise SystemExit("Use preflight, live --allow-paid --budget-usd 45, grade, verify or rerun")
    # Reuse the sealed CLI, including its opt-in, exclusive journals, meter and grader.
    # Only the parent process calls replay. The normal worker functions are unchanged.
    with patch.object(record, "replay", replay):
        runner.main()


if __name__ == "__main__":
    main()
