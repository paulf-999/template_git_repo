#!/bin/bash
# version: 1.0.2
# created: 2026-12-18
# updated: 2026-12-20
set -euo pipefail  # Fail fast, including on unset variables and errors anywhere in a pipeline.

# Description: Replaces the template placeholders in CODEOWNERS, CLAUDE.md, README.md and the PR template's ADR link
#              for a new repo
# Usage: src/sh/init_repo_from_template.sh <owner_handle> <project_name> "<one-line description>" (run from the repo root)

# Load reusable shell script vars & functions
source src/sh/shell_utils.sh

# Catch Ctrl+C, so an interrupted run says so and exits 1
trap handle_interruption SIGINT

#=======================================================================
# Variables
#=======================================================================

CODEOWNERS_FILE=".github/CODEOWNERS"
CLAUDE_FILE="CLAUDE.md"
README_FILE="README.md"
PR_TEMPLATE_FILE=".github/pull_request_template.md"

# placeholders the template ships with
CODEOWNERS_PLACEHOLDER="@your-org/your-team"
CLAUDE_NAME_PLACEHOLDER="<project_name>"
CLAUDE_TODO_PLACEHOLDER="<!-- TODO: what this repo does, who uses it, and anything Claude keeps getting wrong here -->"
README_TEMPLATE_TITLE="# 🧩 Template Git Repo"
# the PR template's ADR link is a full URL, since PR descriptions can't use relative links, so it is read from
# the template itself, whichever repo it names, and repointed at this repo's copy
ADR_LINK_PATTERN='https://github\.com/[^/]+/[^/]+/blob/[^/)]+/docs/adr/adr_template\.md'

TODAY="$(date +%Y-%m-%d)"

#=======================================================================
# Functions
#=======================================================================

# Print how to call the script, then exit 1
usage() {
    log_message "${ERROR}" "Usage: src/sh/init_repo_from_template.sh <owner_handle> <project_name> \"<one-line description>\""
    log_message "${ERROR}" "Example: src/sh/init_repo_from_template.sh paulf-999 databricks_lakehouse \"A small Databricks lakehouse on AWS.\"" false
    exit 1
}

# Check the arguments, so a typo fails before any file changes
validate_args() {
    local OWNER="${1}" NAME="${2}" DESCRIPTION="${3}"
    if [[ ! "${OWNER}" =~ ^[A-Za-z0-9-]+(/[A-Za-z0-9_.-]+)?$ ]]; then
        log_message "${ERROR}" "Owner handle '${OWNER}' must be a GitHub user or org/team, without the @."
        exit 1
    fi
    if [[ ! "${NAME}" =~ ^[a-z0-9_]+$ ]]; then
        log_message "${ERROR}" "Project name '${NAME}' must be snake_case (lowercase letters, digits and underscores)."
        exit 1
    fi
    if [[ -z "${DESCRIPTION}" || "${DESCRIPTION}" == *$'\n'* ]]; then
        log_message "${ERROR}" "Description must be a single, non-empty line."
        exit 1
    fi
}

# Stop unless every file the script edits exists, so it never half-updates a repo
check_files_exist() {
    local FILE
    for FILE in "${CODEOWNERS_FILE}" "${CLAUDE_FILE}" "${README_FILE}" "${PR_TEMPLATE_FILE}"; do
        if ! file_exists "${FILE}"; then
            log_message "${ERROR}" "Missing ${FILE}: run this from the root of a repo made from template_git_repo."
            exit 1
        fi
    done
}

# Replace every literal match of a string in a file, leaving the file untouched when there's no match
# Usage: replace_in_file <file> <old> <new>
replace_in_file() {
    local FILE="${1}" OLD="${2}" NEW="${3}" CONTENT
    CONTENT="$(<"${FILE}")"
    if [[ "${CONTENT}" != *"${OLD}"* ]]; then
        log_message "${DEBUG_DETAILS}" "No '${OLD}' left in ${FILE}, so skipping it." false
        return 0
    fi
    # quoting the match keeps it literal; bash 3.2 would keep quotes round the replacement, so it stays
    # unquoted, and turning off bash 5.2's patsub_replacement stops & in user input meaning the match
    shopt -u patsub_replacement 2>/dev/null || true
    printf '%s\n' "${CONTENT//"${OLD}"/${NEW}}" > "${FILE}"
    log_message "${INFO}" "Updated ${FILE}." false
}

# Swap the template README for a header, title and the description, only while it's still the template's
write_readme() {
    local NAME="${1}" DESCRIPTION="${2}"
    if ! grep -qxF "${README_TEMPLATE_TITLE}" "${README_FILE}"; then
        log_message "${DEBUG_DETAILS}" "${README_FILE} is no longer the template's, so skipping it." false
        return 0
    fi
    printf '%s\n' \
        "<!-- version: 1.0.0 -->" \
        "<!-- created: ${TODAY} -->" \
        "<!-- updated: ${TODAY} -->" \
        "# ${NAME}" \
        "" \
        "${DESCRIPTION}" > "${README_FILE}"
    log_message "${INFO}" "Updated ${README_FILE}." false
}

# Print this repo's "owner/name" from git's origin remote, or nothing if origin isn't on GitHub
github_repo_from_origin() {
    local URL
    URL="$(git remote get-url origin 2>/dev/null || true)"
    # an HTTPS or SSH remote, such as "https://github.com/org/repo.git" or "git@github.com:org/repo.git"
    if [[ "${URL}" =~ ^(https://github\.com/|git@github\.com:)([^/]+/[^/]+)$ ]]; then
        echo "${BASH_REMATCH[2]%.git}"
    fi
}

# Point the PR template's ADR link at this repo's ADR template, or leave it when origin isn't on GitHub
point_adr_link_at_this_repo() {
    local REPO CURRENT_LINK
    REPO="$(github_repo_from_origin)"
    if [[ -z "${REPO}" ]]; then
        log_message "${WARNING}" "No GitHub origin remote, so ${PR_TEMPLATE_FILE}'s ADR link is left as it is." false
        return 0
    fi
    CURRENT_LINK="$(grep -oE "${ADR_LINK_PATTERN}" "${PR_TEMPLATE_FILE}" | head -n 1 || true)"
    if [[ -z "${CURRENT_LINK}" ]]; then
        log_message "${WARNING}" "${PR_TEMPLATE_FILE} has no ADR template link, so there is nothing to repoint." false
        return 0
    fi
    replace_in_file "${PR_TEMPLATE_FILE}" "${CURRENT_LINK}" "https://github.com/${REPO}/blob/main/docs/adr/adr_template.md"
}

#=======================================================================
# Main script logic
#=======================================================================
print_section_header "${DEBUG}" "Script execution started."

if [[ $# -ne 3 ]]; then
    usage
fi
OWNER="${1}"
PROJECT_NAME="${2}"
DESCRIPTION="${3}"

validate_args "${OWNER}" "${PROJECT_NAME}" "${DESCRIPTION}"
check_files_exist

replace_in_file "${CODEOWNERS_FILE}" "${CODEOWNERS_PLACEHOLDER}" "@${OWNER}"
replace_in_file "${CLAUDE_FILE}" "${CLAUDE_NAME_PLACEHOLDER}" "${PROJECT_NAME}"
replace_in_file "${CLAUDE_FILE}" "${CLAUDE_TODO_PLACEHOLDER}" "${DESCRIPTION}"
write_readme "${PROJECT_NAME}" "${DESCRIPTION}"
point_adr_link_at_this_repo

print_section_header "${DEBUG}" "Script execution completed." && echo
