# AGENTS.md

## Rules

- Commit messages use `<Linear ref>/<type>[!]: <description>`, e.g.
  `PLAT-2555/fix: use uv sync --locked`. This repo's own `commit-msg` hook
  enforces it once installed with `uv run pre-commit install`. Valid types are
  the keys of `commit_types` in `git_hooks/common.py`.
- PRs target `main`. The test workflow only runs for pull requests against `main`.
- Never edit the version strings by hand. `bumpver` (driven by the Release
  workflow) owns `version` and `current_version` in `pyproject.toml`, every
  `rev: <version>` line in `README.md`, and the README link in
  `git_hooks/commit_msg.py`. Keep at least one `rev: <current version>` line in
  `README.md` or `bumpver update` will fail to find its pattern.
- Do not release from a local checkout. Releases go through the Release workflow.
- Hook code must stay compatible with Python 3.10 (`requires-python = ">=3.10"`).
  Test tooling needs 3.11+.
- Keep `uv.lock` in sync with `pyproject.toml`: CI installs with `uv sync --locked`.
- Hook ids in `.pre-commit-hooks.yaml` (`commit-msg`, `prepare-commit-msg`) are
  consumed by other repos. Renaming or removing one breaks them.

## What this is

A pre-commit hook repository, not a deployed service. Other repos pin a tag in
their `.pre-commit-config.yaml`.

- `git_hooks/common.py`: commit types, Linear ref and branch regexes.
- `git_hooks/commit_msg.py`: `commit-msg` hook, exits 1 on an invalid message.
- `git_hooks/prepare_commit_msg.py`: `prepare-commit-msg` hook, builds the
  message from the branch name and, if `LINEAR_API_KEY` is set, the Linear issue
  (GraphQL at `api.linear.app`). `DEFAULT_COMMIT_TYPE` defaults to `feat`.
- `git_hooks/test_*.py`: pytest tests, next to the code.
- Console scripts are declared in `[project.scripts]` in `pyproject.toml`.

## Run and test locally

```bash
uv sync --locked --all-groups
uv run pytest
uv run pre-commit run --all-files
uv run commit-msg path/to/message-file
```

## CI

- `.github/workflows/deploy.yaml` ("Run test"): on PRs to `main`, pushes to
  `main` and manual dispatch. Python 3.11, `uv sync --locked --all-groups`,
  `uv run pytest` with coverage, coverage comment on PRs.
- `.github/workflows/style.yaml` ("Style"): on PRs, runs pre-commit via
  `two-inc/actions-public/pre-commit` (Python 3.10). Hooks are in
  `.pre-commit-config.yaml` (pre-commit-hooks, ruff, ruff-format, uv-lock, and
  this repo's own two hooks).
- Dependabot updates GitHub Actions weekly (`.github/dependabot.yml`).

## Release

`.github/workflows/release.yaml` is manual (`workflow_dispatch`, optional
`version` input). It uses the org GitHub App token, runs `uvx bumpver update` on
`main` (CalVer `0Y.0M.0D[-INC0]`), which commits, tags and pushes; the bumpver
pre-commit hook `bin/bumpver-hook.sh` refreshes `uv.lock`. It then runs
`gh release create <tag> --generate-notes`. Consumers bump `rev:` themselves.
