# version: 1.0.0
# created: 2026-12-18
# updated: 2026-12-18
"""Tests that every ADR in docs/adr/log/ states a Status and an allowed Risk level, so a record can't skip either."""

import re

import pytest
from _paths import REPO_ROOT

ADR_DIR = REPO_ROOT / "docs" / "adr" / "log"
# a "- **Field:** value" line, where the Risk Level label matches either case but the value must be lowercase
STATUS = re.compile(r"^- \*\*Status:\*\* (proposed|accepted|superseded by \d{4})$", re.MULTILINE)
RISK_LEVEL = re.compile(r"^- \*\*(?i:Risk level):\*\* (low-risk|medium-risk|high-risk)$", re.MULTILINE)


# MoSCoW: Must — every ADR must state its status and risk level
@pytest.mark.parametrize("adr", sorted(ADR_DIR.glob("[0-9][0-9][0-9][0-9]_*.md")), ids=lambda path: path.name)
def test_adr_states_status_and_risk_level(adr):
    """An ADR missing either field, or using a value outside the allowed list, fails."""
    text = adr.read_text()
    assert STATUS.search(text), f"{adr.name}: add '- **Status:**' with an allowed value"
    assert RISK_LEVEL.search(text), f"{adr.name}: add '- **Risk Level:**' with an allowed value"


# MoSCoW: Should — keeps the ADR log listing every ADR, so none is missed
def test_adr_log_lists_every_adr():
    """Every ADR in docs/adr/log/ has a row in the log's table, and every row links to an ADR that exists."""
    log = (ADR_DIR / "README.md").read_text()
    # a table row whose first cell links to an NNNN_<topic>.md file
    listed = set(re.findall(r"^\| \[[^\]]+\]\(([0-9]{4}_[^)]+\.md)\)", log, flags=re.MULTILINE))
    files = {path.name for path in ADR_DIR.glob("[0-9][0-9][0-9][0-9]_*.md")}
    assert listed == files, f"add rows to log/README.md for {sorted(files - listed)}, remove {sorted(listed - files)}"


# MoSCoW: Should — the field patterns must work before the first ADR exists, or a broken one would pass unseen
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        pytest.param("- **Status:** accepted\n- **Risk Level:** medium-risk\n", True, id="valid_fields_match"),
        pytest.param("- **Status:** superseded by 0002\n- **Risk level:** high-risk\n", True, id="superseded_matches"),
        pytest.param("- **Status:** done\n- **Risk Level:** medium-risk\n", False, id="unknown_status_rejected"),
        pytest.param("- **Status:** accepted\n- **Risk Level:** <low-risk>\n", False, id="placeholder_rejected"),
    ],
)
def test_field_patterns_accept_only_allowed_values(text, expected):
    """A Status and Risk Level from the allowed lists match, and any other value doesn't."""
    assert bool(STATUS.search(text) and RISK_LEVEL.search(text)) is expected, f"unexpected result for: {text!r}"
