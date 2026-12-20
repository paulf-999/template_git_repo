<!-- version: 3.1.7 -->
<!-- created: 2025-09-18 -->
<!-- updated: 2026-12-20 -->
# 🤝 Contributing

For anyone contributing to this repo: the branch, commit and PR conventions to follow.

After cloning, activate a virtualenv (see [Virtualenv setup](../docs/virtualenv_setup.md)) and run `make deps` once, so the pre-commit hooks these conventions rely on are installed. `make deps` stops if no virtualenv is active, so packages never land in your system Python.

---

## 🌱 Branching

Follow the rules in [Git Branching Strategy](../docs/git_branching_strategy.md). Branch names are automatically validated by the pre-commit hook at `src/sh/git/git_validate_branch_name.sh`.

## 📝 Commits

Follow [Conventional Commits](https://www.conventionalcommits.org/) using the format `type(scope): imperative description`, where `type` is a Conventional Commits type such as `feat`, `fix` or `docs`, and `scope` is the area of the repo affected (e.g. `makefile`, `pre-commit`, `ci`). A commit-msg hook runs commitlint, which rejects any message not in this format, and `src/sh/git/git_commit.sh` lists every type it allows.

Examples:

- `feat(pre-commit): add ruff`
- `fix(makefile): run pytest from make test`

To build a valid message interactively, stage your files and run `src/sh/git/git_commit.sh`. It offers the top-level folders of the staged files as the scope, or lets you type your own.

## 🔀 Pull Requests

- Use the [PR template](pull_request_template.md) and fill in every section not marked optional.
- Write the PR title in the same `type(scope): description` format as a commit, because squash merges use it as the commit message on `main` and CI checks it.
- Keep PRs small and focused — split into multiple PRs by logical area if a change goes over the file limit, or use a `release/` branch for one bulk change (see [Exceptions for Large Changes](../docs/git_branching_strategy.md#-exceptions-for-large-changes--use-the-release-prefix)).
- Tick one **Type**, and one **Risk Level**, which CI checks. A breaking change is Medium- or High-Risk, and a High-Risk PR must link an ADR or give an `ADR not needed:` reason.
- Pre-commit hooks must pass before raising a PR — fix the underlying issue rather than bypassing with `--no-verify`.
- Run `make test` and make sure it passes before raising a PR.
