# version: 1.0.0
# created: 2026-12-18
# updated: 2026-12-18
"""Tests for the PR risk-level check: one level ticked, an ADR or reason if high-risk, and a Dependabot skip."""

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


def run_check(body, author="a-contributor"):
    """Run the risk-level check on the given PR body and author, and return the full result."""
    return subprocess.run(
        ["bash", str(SCRIPT), body, author],
        cwd=REPO_ROOT,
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
        pytest.param("| ✅ | 🟡 **medium-risk** | a fix |\n", "dev", 0, id="older_table_layout_counts"),
        pytest.param("| ✅ | `medium-risk` | a fix |\n", "dev", 0, id="older_backtick_level_counts"),
        pytest.param("| ✅ | medium-risk | a fix |\n", "dev", 1, id="unformatted_level_ignored"),
        pytest.param(TYPE_SECTION + risk_section(), "dev", 1, id="none_ticked_and_other_box_ignored"),
        pytest.param(risk_section(low="x", high="x"), "dev", 1, id="two_ticked"),
        pytest.param(risk_section(), "dependabot[bot]", 0, id="dependabot_skips"),
        pytest.param(
            "- [x] `medium-risk`: a fix.\n- [ ] `high-risk`: a rename.\n", "dev", 0, id="old_list_layout_counts"
        ),
        pytest.param("- [x]`medium-risk`: a fix.\n", "dev", 1, id="list_tick_without_a_space_ignored"),
    ],
)
def test_a_pr_ticks_exactly_one_risk_level(body, author, expected_code):
    """Exactly one ticked level passes and none or several fail, unless it's Dependabot's PR."""
    result = run_check(body, author)
    assert result.returncode == expected_code, f"expected exit {expected_code}: {result.stdout}"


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
        pytest.param("See [ADR 0003](docs/adr/log/0003_x.md).\n", " ", "x", 0, id="high_risk_with_adr_link_passes"),
        pytest.param(
            "ADR not needed: a one-off rename.\n", " ", "x", 0, id="high_risk_with_adr_not_needed_reason_passes"
        ),
        pytest.param("- ADR not needed: a one-off rename.\n", " ", "x", 0, id="adr_not_needed_as_bullet_passes"),
        pytest.param("ADR not needed:\n", " ", "x", 1, id="adr_not_needed_without_reason_fails"),
        pytest.param("No ADR: a one-off column rename.\n", " ", "x", 0, id="older_no_adr_reason_passes"),
        pytest.param("Plan: require docs/adr/log/ in the body.\n", " ", "x", 1, id="unlinked_adr_path_fails"),
        pytest.param("", "x", " ", 0, id="medium_risk_without_adr_passes"),
    ],
)
def test_a_high_risk_pr_links_an_adr_or_says_why_not(extra, medium, high, expected_code):
    """A high-risk PR needs an ADR link or an "ADR not needed:" reason, while lower levels need neither."""
    result = run_check(risk_section(medium=medium, high=high) + "\n" + extra)
    assert result.returncode == expected_code, f"expected exit {expected_code}: {result.stdout}"
