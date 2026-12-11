# Contributing

## Start with an issue

Find or open a GitHub issue before starting each distinct behaviour change or documentation task. Describe the problem, the outcome you want and how someone else can check it. For an experiment, include the input and the observation that would count as success or failure.

Keep related implementation, tests and documentation together when they serve the same outcome. Give independent work its own issue. Issue and commit counts are not targets.

## Work in small steps

Use a branch you can push to, including a branch on your fork. Each commit should make one coherent change that a reviewer can understand on its own.

1. Run the focused checks for the change locally. For documentation, check the examples, links and formatting. For code, run the affected tests. Never use GitHub Actions for CI or any other purpose.
2. Stage only the intended paths, for example `git add -- README.md`. Review `git diff --cached --name-only` before inspecting `git diff --cached`, then run `git diff --cached --check`.
3. Reference the issue in every commit. For example, `Describe the migration inputs (#123)` records progress. Use `Closes #123` in the final relevant commit only after the acceptance checks pass.
4. Push each commit immediately. Verify that the remote branch points to that commit before making the next one. If the push fails or the IDs differ, resolve the discrepancy first.

For example, if your branch is `migration-inputs` and your remote is `origin`, run the following after each commit.

```sh
git push -u origin HEAD:refs/heads/migration-inputs
git rev-parse HEAD
git ls-remote --exit-code origin refs/heads/migration-inputs
```

Compare the local commit ID with the first field of the remote result. Use your own remote and branch names. When opening a pull request, link the issue and describe the local checks, results and any limitations. For a fork, use the upstream issue reference, such as `owner/repo#123`.

## Keep credentials private

Keep local credentials in an ignored `.env` file. Before adding credentials, check that `git check-ignore -v -- .env` shows an ignore rule and `git ls-files -- .env` prints nothing. Never force-add local environment files. Only a sanitised `.env.example` with placeholders is suitable for sharing.

Keep secrets and private data out of prompts, fixtures, logs, screenshots, commits, issues and pull requests. Review any generated output before sharing it.
