# version: 1.0.3
# created: 2026-12-18
# updated: 2026-12-20
"""Tests for the PR risk-level check: one level ticked, an ADR or reason if high-risk, and a Dependabot skip."""

import os
import re
import subprocess

import pytest
from _paths import REPO_ROOT, SCRIPTS_DIR

SCRIPT = SCRIPTS_DIR / "git" / "git_validate_risk_level.sh"
TYPE_SECTION = "## Type of PR Change\n\n- [x] :sparkles: **Feature**: Adds new functionality.\n"


def risk_section(low=" ", medium=" ", high=" "):
    """Return a PR body's risk-level checklist, as the PR template lays it out, with each box marked as given."""
    return (
        "### :traffic_light: Risk Level\n\n"
        f"- [{low}] 🟢 **Low-Risk**: Little: nobody else relies on what it changes.\n"
        f"- [{medium}] 🟡 **Medium-Risk**: Some: others rely on it, but a revert fully undoes the harm.\n"
        f"- [{high}] 🔴 **High-Risk**: Lasting: a revert won't fully undo it.\n"
    )


def run_check(body, author="a-contributor", env_overrides=None):
    """Run the risk-level check on the given PR body and author, and return the full result."""
    # CI sets GITHUB_REPOSITORY, so drop it unless a test sets its own, keeping every run the same
    env = {key: value for key, value in os.environ.items() if key != "GITHUB_REPOSITORY"}
    return subprocess.run(
        ["bash", str(SCRIPT), body, author],
        cwd=REPO_ROOT,
        env={**env, **(env_overrides or {})},
        capture_output=True,
        text=True,
        check=False,
    )


# MoSCoW: Must — the check's core job: exactly one risk level per PR
@pytest.mark.parametrize(
    ("body", "author", "expected_code"),
    [
        pytest.param(TYPE_SECTION + risk_section(medium="x"), "dev", 0, id="one_ticked"),
        pytest.param(risk_section(medium="X"), "dev", 0, id="capital_x_counts"),
        pytest.param("- [x] 🟡 Medium-Risk: a fix.\n", "dev", 1, id="unformatted_level_ignored"),
        pytest.param("| ✅ | 🟡 **medium-risk** | a fix |\n", "dev", 1, id="table_layout_ignored"),
        pytest.param(TYPE_SECTION + risk_section(), "dev", 1, id="none_ticked_and_other_box_ignored"),
        pytest.param(risk_section(low="x", high="x"), "dev", 1, id="two_ticked"),
        pytest.param(risk_section(), "dependabot[bot]", 0, id="dependabot_skips"),
        pytest.param("- [x]🟡 **Medium-Risk**: a fix.\n", "dev", 1, id="tick_without_a_space_ignored"),
    ],
)
def test_a_pr_ticks_exactly_one_risk_level(body, author, expected_code):
    """Exactly one ticked level passes and none or several fail, unless it's Dependabot's PR."""
    result = run_check(body, author)
    assert result.returncode == expected_code, f"expected exit {expected_code}: {result.stdout}{result.stderr}"


# MoSCoW: Should — a failure must tell the author what to tick
def test_a_failure_lists_the_allowed_levels():
    """A failure explains itself and names every allowed level, so the author knows what to tick."""
    result = run_check(risk_section())
    assert "ERROR" in result.stdout, f"expected an ERROR: {result.stdout}"
    for level in ("low-risk", "medium-risk", "high-risk"):
        assert level in result.stdout, f"expected {level} in the error: {result.stdout}"


# MoSCoW: Must — a template edit mustn't break the check on every PR
def test_the_template_offers_the_scripts_levels():
    """The PR template's Risk Level checkboxes name exactly the script's levels, so editing one can't break every PR."""
    template = (REPO_ROOT / ".github" / "pull_request_template.md").read_text()
    # take the Risk Level section, then each checkbox's bold level name, and compare with ALLOWED_RISK_LEVELS
    heading = "### :traffic_light: Risk Level"
    assert heading in template, f"the PR template has no '{heading}' heading"
    risk_section_text = template.split(heading, 1)[1].split("\n## ", 1)[0]
    template_levels = [
        level.lower()
        for level in re.findall(r"^- \[ \] \S+ \*\*([A-Za-z-]+)\*\*", risk_section_text, flags=re.MULTILINE)
    ]
    allowed = re.search(r"^ALLOWED_RISK_LEVELS=\((.*)\)$", SCRIPT.read_text(), flags=re.MULTILINE)
    assert allowed, "the script has no ALLOWED_RISK_LEVELS=(...) line"
    script_levels = re.findall(r'"([^"]+)"', allowed.group(1))
    assert template_levels == script_levels, f"template levels {template_levels}, script levels {script_levels}"


# MoSCoW: Must — a high-risk PR must record its decision
@pytest.mark.parametrize(
    ("extra", "medium", "high", "expected_code"),
    [
        pytest.param("", " ", "x", 1, id="high_risk_without_adr_fails"),
        pytest.param(
            "ADR not needed: a one-off rename.\n", " ", "x", 0, id="high_risk_with_adr_not_needed_reason_passes"
        ),
        pytest.param("- ADR not needed: a one-off rename.\n", " ", "x", 0, id="adr_not_needed_as_bullet_passes"),
        pytest.param("ADR not needed:\n", " ", "x", 1, id="adr_not_needed_without_reason_fails"),
        pytest.param("Plan: require docs/adr/log/ in the body.\n", " ", "x", 1, id="unlinked_adr_path_fails"),
        pytest.param("", "x", " ", 0, id="medium_risk_without_adr_passes"),
    ],
)
def test_a_high_risk_pr_links_an_adr_or_says_why_not(extra, medium, high, expected_code):
    """A high-risk PR needs an ADR link or an "ADR not needed:" reason, while lower levels need neither."""
    result = run_check(risk_section(medium=medium, high=high) + "\n" + extra)
    assert result.returncode == expected_code, f"expected exit {expected_code}: {result.stdout}{result.stderr}"


# MoSCoW: Must — a high-risk PR can't pass on a link to an ADR that doesn't exist, or that lives in another repo
@pytest.mark.parametrize(
    ("link", "expected_code"),
    [
        pytest.param("docs/adr/log/0001_rename.md", 0, id="relative_link_to_existing_adr_passes"),
        pytest.param(
            "https://github.com/org/repo/blob/feature/x/docs/adr/log/0001_rename.md#why",
            0,
            id="full_url_into_this_repo_passes",
        ),
        pytest.param(
            "https://github.com/other/repo/blob/main/docs/adr/log/0001_rename.md",
            1,
            id="full_url_to_another_repo_fails",
        ),
        pytest.param("docs/adr/log/0002_missing.md", 1, id="link_to_missing_adr_fails"),
        pytest.param("docs/adr/log/README.md", 1, id="link_to_the_log_not_an_adr_fails"),
        pytest.param("docs/elsewhere/docs/adr/log/0001_rename.md", 1, id="adr_name_under_another_path_fails"),
    ],
)
def test_a_high_risk_adr_link_must_point_at_an_adr_that_exists(tmp_path, link, expected_code):
    """A linked ADR counts only if it's in this repo and its file exists in the ADR log."""
    (tmp_path / "0001_rename.md").write_text("# ADR 0001: rename\n")
    (tmp_path / "README.md").write_text("# ADR Log\n")
    env = {"ADR_LOG_DIR": str(tmp_path), "GITHUB_REPOSITORY": "org/repo"}
    result = run_check(risk_section(high="x") + f"\nSee [ADR]({link}).\n", env_overrides=env)
    assert result.returncode == expected_code, f"expected exit {expected_code}: {result.stdout}{result.stderr}"
