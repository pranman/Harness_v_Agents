# Repository instructions

## Delegation

- The main chat always acts as orchestrator. It plans the work, assigns tasks, reviews subagent reports, and communicates with the user.
- Delegate all execution to subagents, including investigation, file changes, testing, verification, and Git operations. The main chat must never perform these steps itself.
- Run every subagent with `model="gpt-6.3-astra"` and `reasoning_effort="ultra"`. If either setting is unavailable, stop and tell the user. Do not substitute another model or reasoning level.

## Automation

Never use GitHub Actions for CI or any other purpose. Do not create, enable, or trigger GitHub Actions workflows. Have subagents run checks locally.
