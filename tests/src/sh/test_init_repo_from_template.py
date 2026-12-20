# version: 1.0.4
# created: 2026-12-18
# updated: 2026-12-20
"""Tests for the script that fills the template placeholders in CODEOWNERS, CLAUDE.md, README.md and the PR template."""

import subprocess

import pytest
from _git_repo import isolated_git_repo
from _paths import REPO_ROOT, SCRIPTS_DIR

SCRIPT = SCRIPTS_DIR / "init_repo_from_template.sh"
# the template's placeholders, kept here so the tests still pass after the script has run on this repo
TEMPLATE_FILES = {
    ".github/CODEOWNERS": "*                 @your-org/your-team\ndocs/             @your-org/your-team\n",
    "CLAUDE.md": (
        "# CLAUDE.md — <project_name>\n\n## Project\n\n"
        "<!-- TODO: what this repo does, who uses it, and anything Claude keeps getting wrong here -->\n"
    ),
    "README.md": "<!-- version: 2.1.4 -->\n# 🧩 Template Git Repo\n\nTemplate text.\n",
    ".github/pull_request_template.md": (
        "**[:scroll: ADR Needed?](https://github.com/paulf-999/template_git_repo/blob/main/docs/adr/adr_template.md)**\n"
    ),
}
FILES = list(TEMPLATE_FILES)
OWNER = "paulf-999"
NAME = "databricks_lakehouse"
DESCRIPTION = "A small Databricks lakehouse on AWS, built to learn the platform."


@pytest.fixture
def repo(tmp_path):
    """Create a repo holding the four template files the script edits, with their placeholders."""
    env = isolated_git_repo(tmp_path)
    for path, text in TEMPLATE_FILES.items():
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text(text)
    return tmp_path, env


def run_script(repo, env, *args):
    """Run the script from the repo root with the given arguments, and return the full result."""
    return subprocess.run(["bash", str(SCRIPT), *args], cwd=repo, env=env, capture_output=True, text=True, check=False)


def contents(repo):
    """Return each edited file's text, keyed by path."""
    return {path: (repo / path).read_text() for path in FILES}


# MoSCoW: Must — the script's core job: every placeholder replaced
def test_placeholders_are_replaced(repo):
    """CODEOWNERS gets the owner, CLAUDE.md the name and description, and README.md the new title."""
    path, env = repo
    result = run_script(path, env, OWNER, NAME, DESCRIPTION)
    assert result.returncode == 0, result.stderr
    files = contents(path)
    assert "@your-org/your-team" not in files[".github/CODEOWNERS"], "CODEOWNERS placeholder should be gone"
    assert f"@{OWNER}" in files[".github/CODEOWNERS"], "CODEOWNERS should name the owner"
    assert f"# CLAUDE.md — {NAME}" in files["CLAUDE.md"], "CLAUDE.md title should use the project name"
    assert DESCRIPTION in files["CLAUDE.md"] and "<!-- TODO" not in files["CLAUDE.md"], "CLAUDE.md TODO not filled"
    # [3:] skips the version, created and updated header lines the script writes first
    assert files["README.md"].splitlines()[3:] == [f"# {NAME}", "", DESCRIPTION], "README should be title + description"


# MoSCoW: Must — the script must be safe to re-run
def test_second_run_changes_nothing(repo):
    """Running the script twice leaves the files exactly as the first run did."""
    path, env = repo
    run_script(path, env, OWNER, NAME, DESCRIPTION)
    first = contents(path)
    # a new description proves the re-run doesn't rewrite files whose placeholders are already gone
    result = run_script(path, env, OWNER, NAME, "A different description.")
    assert result.returncode == 0, result.stderr
    assert contents(path) == first, "a second run should not change any file"


# MoSCoW: Must — bad input fails before any file changes
@pytest.mark.parametrize(
    "args",
    [
        (OWNER, NAME),
        ("@paulf-999", NAME, DESCRIPTION),
        (OWNER, "Databricks-Lakehouse", DESCRIPTION),
        (OWNER, NAME, ""),
        (OWNER, NAME, "Line one\nLine two"),
    ],
    ids=["missing description", "owner with @", "name not snake_case", "empty description", "multi-line description"],
)
def test_bad_arguments_fail_without_changes(repo, args):
    """Missing or invalid arguments exit non-zero and leave every file untouched."""
    path, env = repo
    before = contents(path)
    result = run_script(path, env, *args)
    assert result.returncode != 0, "bad arguments should fail"
    assert contents(path) == before, "no file should change on bad arguments"


# MoSCoW: Should — user text with & and / is written literally
def test_special_characters_are_kept_literally(repo):
    """A description with &, / and backslashes lands in the files exactly as given."""
    path, env = repo
    description = r"Bronze & silver / gold \ dbt"
    result = run_script(path, env, OWNER, NAME, description)
    assert result.returncode == 0, result.stderr
    assert description in contents(path)["CLAUDE.md"], "special characters should be kept literally"


# MoSCoW: Should — a missing file stops the run before any edit
def test_missing_file_fails_without_changes(repo):
    """With CLAUDE.md missing, the script fails and leaves CODEOWNERS untouched."""
    path, env = repo
    (path / "CLAUDE.md").unlink()
    before = (path / ".github/CODEOWNERS").read_text()
    result = run_script(path, env, OWNER, NAME, DESCRIPTION)
    assert result.returncode != 0, "a missing file should fail"
    assert (path / ".github/CODEOWNERS").read_text() == before, "CODEOWNERS should be untouched"


# MoSCoW: Should — a GitHub team can own the repo, not just a user
def test_team_owner_is_written_to_codeowners(repo):
    """An org/team owner lands in CODEOWNERS with an @ in front."""
    path, env = repo
    result = run_script(path, env, "acme/data-team", NAME, DESCRIPTION)
    assert result.returncode == 0, result.stderr
    assert "@acme/data-team" in contents(path)[".github/CODEOWNERS"], "CODEOWNERS should name the team"


# MoSCoW: Should — a README someone has already rewritten is never overwritten
def test_changed_readme_is_left_alone(repo):
    """With the template's README title gone, README.md stays exactly as it was."""
    path, env = repo
    readme = "# my_repo\n\nAlready written by hand.\n"
    (path / "README.md").write_text(readme)
    result = run_script(path, env, OWNER, NAME, DESCRIPTION)
    assert result.returncode == 0, result.stderr
    assert contents(path)["README.md"] == readme, "a changed README should be left alone"


# MoSCoW: Should — a new repo's PR template links its own ADR template, not template_git_repo's
@pytest.mark.parametrize(
    ("remote", "expected_repo"),
    [
        pytest.param("https://github.com/acme/widgets.git", "acme/widgets", id="https_remote"),
        pytest.param("git@github.com:acme/widgets.git", "acme/widgets", id="ssh_remote"),
        pytest.param(None, "paulf-999/template_git_repo", id="no_remote_leaves_the_link"),
        pytest.param(
            "https://gitlab.com/acme/widgets.git", "paulf-999/template_git_repo", id="gitlab_remote_leaves_the_link"
        ),
    ],
)
def test_adr_link_points_at_the_new_repo(repo, remote, expected_repo):
    """The PR template's ADR link names the repo from a GitHub origin remote, and stays as it was otherwise."""
    path, env = repo
    if remote:
        subprocess.run(["git", "remote", "add", "origin", remote], cwd=path, env=env, check=True)
    result = run_script(path, env, OWNER, NAME, DESCRIPTION)
    assert result.returncode == 0, result.stderr
    link = f"https://github.com/{expected_repo}/blob/main/docs/adr/adr_template.md"
    assert link in contents(path)[".github/pull_request_template.md"], f"expected the ADR link to name {expected_repo}"


# MoSCoW: Should — the real PR template's link must be one the script finds, or the repoint silently does nothing
def test_real_pr_template_link_is_repointed(repo):
    """Run on a copy of this repo's real PR template, the script points its ADR link at the new repo."""
    path, env = repo
    (path / ".github/pull_request_template.md").write_text((REPO_ROOT / ".github/pull_request_template.md").read_text())
    subprocess.run(
        ["git", "remote", "add", "origin", "https://github.com/acme/widgets.git"], cwd=path, env=env, check=True
    )
    result = run_script(path, env, OWNER, NAME, DESCRIPTION)
    assert result.returncode == 0, result.stderr
    link = "https://github.com/acme/widgets/blob/main/docs/adr/adr_template.md"
    assert link in contents(path)[".github/pull_request_template.md"], (
        "the real template's ADR link should be repointed"
    )
    assert (REPO_ROOT / "docs/adr/adr_template.md").is_file(), "the linked ADR template should exist"
