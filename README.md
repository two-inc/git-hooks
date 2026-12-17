# git-hooks

Custom git hooks we use at Two, published as a [pre-commit](https://pre-commit.com)
hook repository. They enforce commit messages of the form:

```
<Linear ref>/<conventional commit type>[!]: <description>
```

for example `T-5482/feat: Amazing new feature`.

## Hooks

Defined in [.pre-commit-hooks.yaml](.pre-commit-hooks.yaml):

| Hook id | Stage | What it does |
| --- | --- | --- |
| `commit-msg` | `commit-msg` | Rejects a commit whose message does not match the format above. Messages starting with `Merge `, `Revert ` or `Bump version ` are also accepted. |
| `prepare-commit-msg` | `prepare-commit-msg` | Fills in the Linear ref and commit type from the branch name before the editor opens. |

A Linear ref is one to four letters (either case), a hyphen and one to five
digits, e.g. `T-123`, `PLAT-42`, `inf-7`. Valid commit types are listed in
[git_hooks/common.py](git_hooks/common.py) (`build`, `chore`, `ci`, `docs`,
`fix`, `feat`, `feat!`, `hotfix`, `perf`, `refactor`, `revert`, `style`, `test`).

### How `prepare-commit-msg` reads the branch name

| Branch | Prepared message |
| --- | --- |
| `T-123-add-thing` | `T-123/feat: Add thing` |
| `fix/PLAT-42-broken-login` | `PLAT-42/fix: Broken login` |
| `someone/t-10860-improve-logic` | `T-10860/feat: Improve logic` |

A prefix before `/` that is a commit type sets the type; anything else falls
back to `DEFAULT_COMMIT_TYPE`. If you type a title yourself (e.g. `git commit -m
"docs: tidy readme"`), the hook keeps it and only adds the Linear ref, plus
the commit type if the title has none.

Optional environment variables:

- `LINEAR_API_KEY`: a Linear personal API key. When set, and no title was given,
  the title and description of the Linear issue are fetched and used.
- `DEFAULT_COMMIT_TYPE`: commit type used when none is found (default `feat`).

## Add the hooks to a repo

1. Install pre-commit, e.g. `brew install pre-commit`.
2. Add this to the repo's `.pre-commit-config.yaml`. Use the latest tag from
   [releases](https://github.com/two-inc/git-hooks/releases) as `rev`.

   ```yaml
   default_install_hook_types: [pre-commit, commit-msg, prepare-commit-msg]
   repos:
     - repo: https://github.com/two-inc/git-hooks
       rev: 26.10.06
       hooks:
         - id: commit-msg
         - id: prepare-commit-msg
   ```

   Use `repo: git@github.com:two-inc/git-hooks.git` to fetch over SSH instead.
   Either hook can be used on its own.

3. Run `pre-commit install`. Without `default_install_hook_types`, run
   `pre-commit install --hook-type commit-msg --hook-type prepare-commit-msg`.

## Development

Requires [uv](https://docs.astral.sh/uv/). The hooks support Python 3.10+, but
the `test` dependency group needs Python 3.11+ (CI uses 3.11).

```bash
uv sync --locked --all-groups   # create .venv with runtime and test dependencies
uv run pytest                   # run tests with coverage
uv run pre-commit install       # install this repo's own hooks
uv run pre-commit run --all-files
```

To try a hook against a message file directly:

```bash
uv run commit-msg path/to/COMMIT_EDITMSG
```

CI (on pull requests to `main`):

- **Run test** ([deploy.yaml](.github/workflows/deploy.yaml)): `uv sync --locked
  --all-groups` then `uv run pytest`, and posts a coverage report on the PR. Also
  runs on pushes to `main`.
- **Style** ([style.yaml](.github/workflows/style.yaml)): runs the pre-commit
  hooks via the shared `two-inc/actions-public/pre-commit` action.

## Release

Run the [Release workflow](https://github.com/two-inc/git-hooks/actions/workflows/release.yaml)
(Actions -> Release -> Run workflow). It runs `bumpver update` on `main`, which
commits the bump, tags it with today's [CalVer](https://calver.org/) version and
pushes, then creates a GitHub release with generated notes. Set `version` to
override the date-based version. Then bump `rev:` in consuming repos.

`bumpver` rewrites the version in `pyproject.toml`, the `rev:` lines in this
README and the README link in `git_hooks/commit_msg.py`, and its pre-commit hook
([bin/bumpver-hook.sh](bin/bumpver-hook.sh)) refreshes `uv.lock`. Do not edit
those version strings by hand.

## Troubleshooting

- **Commit rejected with "Commit message needs to be prefixed with a reference
  to a Linear issue"**: the `commit-msg` hook did not match the format. Reword
  with `git commit --amend`, or rename the branch so `prepare-commit-msg` can
  find the ref.
- **`prepare-commit-msg` did nothing**: it exits quietly when `HEAD` is detached
  (e.g. during a rebase) and when the message is already valid.
- **"Error fetching issue details from Linear" in the editor**: the Linear API
  call failed (bad or expired `LINEAR_API_KEY`, or no network). The message
  falls back to the branch name. When git's editor template is absent, the
  failure is silently ignored.
- **CI fails at `uv sync --locked`**: `uv.lock` is out of date with
  `pyproject.toml`. Run `uv lock` and commit the result.
- **Release run failed after pushing the tag**: the tag exists but the GitHub
  release does not. Create it with `gh release create <tag> --generate-notes`.
