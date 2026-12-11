# Repository instructions

## Delegation

- The main chat always acts as orchestrator. It plans the work, assigns tasks, reviews subagent reports, and communicates with the user.
- Delegate all execution to subagents, including investigation, file changes, testing, verification, and Git operations. The main chat must never perform these steps itself.
- Run every subagent with `model="gpt-6.3-astra"` and `reasoning_effort="ultra"`. If either setting is unavailable, stop and tell the user. Do not substitute another model or reasoning level.

## Issue-led workflow

- Before each distinct behaviour change or documentation task, have a subagent find or open a concrete GitHub issue with a clear outcome and acceptance checks. Include the issue number when delegating the work.
- Make small, independently meaningful commits. Run focused checks locally, stage only named paths, and review the staged diff. Keep credentials, local environment files and sensitive outputs out of Git.
- Reference the issue number in every commit. Use `Closes #123` only in the final commit that satisfies the issue.
- Push each commit immediately to the intended branch and verify the remote tip matches the local commit before making another commit. If the push or verification fails, stop and report it.
- Issue and commit counts are not targets. See [CONTRIBUTING.md](CONTRIBUTING.md) for the workflow.

## Automation

Never use GitHub Actions for CI or any other purpose. Do not create, enable, or trigger GitHub Actions workflows. Have subagents run checks locally.
