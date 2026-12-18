#!/bin/bash
# version: 1.0.1
# created: 2026-12-18
# updated: 2026-12-18
set -euo pipefail  # Fail fast, including on unset variables and errors anywhere in a pipeline.

# Description: Fail a PR whose body doesn't tick exactly one allowed risk level, or ticks high-risk with no ADR link
#              or "ADR not needed:" reason, unless Dependabot opened it
# Usage: src/sh/git/git_validate_risk_level.sh "<pr body>" "<pr author>" (run from the repo root, with the body from
#        the PR event, so no checkout of the PR is needed)

# Load reusable shell script vars & functions
source src/sh/shell_utils.sh

# Catch Ctrl+C, so an interrupted run says so and exits 1
trap handle_interruption SIGINT

#=======================================================================
# Variables
#=======================================================================

# the PR body, which may be empty
PR_BODY="${1-}"
PR_AUTHOR="${2:?Required: login of the PR author (arg 2)}"
# the risk levels a PR can tick, matching the PR template's Risk Level section
ALLOWED_RISK_LEVELS=("low-risk" "medium-risk" "high-risk")
# a markdown link to an ADR, such as "[ADR 0001](docs/adr/log/0001_x.md)"
ADR_LINK_PATTERN='\]\([^)]*docs/adr/log/[^)]+\)'
# a line, or bullet, giving the reason a high-risk PR needs no ADR, such as "ADR not needed: a one-off rename"
ADR_NOT_NEEDED_PATTERN='^[[:space:]]*(- )?ADR not needed:[[:space:]]*[^[:space:]]'

#=======================================================================
# Functions
#=======================================================================

# Print a pattern for a ticked checkbox naming one of the given levels, as the PR template lays them out,
# such as "- [x] 🟢 **Low-Risk**: ...", where the emoji is optional
# Usage: ticked_level_pattern <level1|level2|...>
ticked_level_pattern() {
    echo "^[[:space:]]*- \[x\][[:space:]]+([^[:space:]]+[[:space:]]+)?\*\*(${1})\*\*"
}

# Exit 1 unless exactly one allowed risk level is ticked
check_risk_level() {
    local LEVELS TICKED
    LEVELS="$(IFS='|'; echo "${ALLOWED_RISK_LEVELS[*]}")"
    # grep exits 1 when nothing matches, so don't let set -e stop the script
    TICKED="$(grep -ciE "$(ticked_level_pattern "${LEVELS}")" <<< "${PR_BODY}" || true)"
    if [[ "${TICKED}" -ne 1 ]]; then
        print_section_header "${ERROR}" "ERROR: the PR ticks ${TICKED} risk levels, but must tick exactly one."
        echo "Tick one of these in the PR description's Risk Level section: ${ALLOWED_RISK_LEVELS[*]}."
        exit 1
    fi
    print_section_header "${INFO}" "SUCCESS: the PR ticks one risk level."
}

# Exit 1 if high-risk is ticked but the body neither links an ADR nor says why it needs none
check_adr_for_high_risk() {
    grep -qiE "$(ticked_level_pattern "high-risk")" <<< "${PR_BODY}" || return 0
    if grep -qE -e "${ADR_LINK_PATTERN}" -e "${ADR_NOT_NEEDED_PATTERN}" <<< "${PR_BODY}"; then
        print_section_header "${INFO}" "SUCCESS: the high-risk PR links an ADR or says why not."
        return 0
    fi
    print_section_header "${ERROR}" "ERROR: the PR ticks high-risk but neither links an ADR nor says why not."
    echo "Link its ADR in docs/adr/log/ as a markdown link, or add a line starting 'ADR not needed:' and the reason."
    exit 1
}

#=======================================================================
# Main script logic
#=======================================================================
print_section_header "${DEBUG}" "Script execution started."

# Dependabot can't tick a box, so its PRs skip the check
if [[ "${PR_AUTHOR}" == "dependabot[bot]" ]]; then
    print_section_header "${INFO}" "Dependabot PR - skip risk level check." && echo
    exit 0
fi

check_risk_level
check_adr_for_high_risk

print_section_header "${DEBUG}" "Script execution completed." && echo
