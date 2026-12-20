#!/bin/bash
# version: 1.0.3
# created: 2026-12-18
# updated: 2026-12-20
set -euo pipefail  # Fail fast, including on unset variables and errors anywhere in a pipeline.

# Description: Fail a PR whose body doesn't tick exactly one allowed risk level, or ticks high-risk with no link to an
#              existing ADR or "ADR not needed:" reason, unless Dependabot opened it
# Usage: src/sh/git/git_validate_risk_level.sh "<pr body>" "<pr author>" (run from the root of the PR's checkout,
#        with the body from the PR event, so a linked ADR is looked for in the PR's own files)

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
# where ADRs live; CI checks out the PR's merge commit, so an ADR added in the same PR is found here
ADR_LOG_DIR="${ADR_LOG_DIR:-docs/adr/log}"
# this repo as "owner/name", which GitHub Actions sets, so a full link to an ADR must point here, not at another repo
GITHUB_REPOSITORY="${GITHUB_REPOSITORY-}"
# a markdown link's target, such as "docs/adr/log/0001_x.md" in "[ADR 0001](docs/adr/log/0001_x.md)"
LINK_TARGET_PATTERN='\]\([^)[:space:]]+\)'
# an ADR's path in this repo, with the file name, such as "0001_x.md", in group 2
ADR_PATH_PATTERN='^(\./|/)?docs/adr/log/([0-9]{4}_[^/]+\.md)$'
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

# Print a link target's path within this repo: itself if relative, the part after the ref if it's a full
# GitHub URL to this repo, or nothing if it points anywhere else
# Usage: path_in_this_repo <link target>
path_in_this_repo() {
    local TARGET="${1%%#*}" PREFIX="https://github.com/${GITHUB_REPOSITORY}/blob/"
    if [[ "${TARGET}" != *://* ]]; then
        echo "${TARGET}"
    elif [[ -n "${GITHUB_REPOSITORY}" && "${TARGET}" == "${PREFIX}"* ]]; then
        # drop the ref, such as "main/", leaving "docs/adr/log/0001_x.md"
        echo "docs/${TARGET#"${PREFIX}"*/docs/}"
    fi
}

# Exit 0 if the body links at least one ADR in this repo whose file exists in ADR_LOG_DIR
links_an_existing_adr() {
    local TARGET ADR_PATH
    while IFS= read -r TARGET; do
        ADR_PATH="$(path_in_this_repo "${TARGET:2:${#TARGET}-3}")"
        if [[ "${ADR_PATH}" =~ ${ADR_PATH_PATTERN} && -f "${ADR_LOG_DIR}/${BASH_REMATCH[2]}" ]]; then
            return 0
        fi
    done < <(grep -oE "${LINK_TARGET_PATTERN}" <<< "${PR_BODY}" || true)
    return 1
}

# Exit 1 if high-risk is ticked but the body neither links an existing ADR nor says why it needs none
check_adr_for_high_risk() {
    grep -qiE "$(ticked_level_pattern "high-risk")" <<< "${PR_BODY}" || return 0
    if links_an_existing_adr || grep -qE "${ADR_NOT_NEEDED_PATTERN}" <<< "${PR_BODY}"; then
        print_section_header "${INFO}" "SUCCESS: the high-risk PR links an ADR or says why not."
        return 0
    fi
    print_section_header "${ERROR}" "ERROR: the PR ticks high-risk but neither links an ADR that exists nor says why not."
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
