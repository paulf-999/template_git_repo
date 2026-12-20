<!-- Replace or delete every [bracketed] placeholder line before you open the PR. Write each section for a reviewer with no prior knowledge of the change, and include only what they need to know to review it. Tick one Type checkbox and one Risk Level checkbox. -->

# :pencil2: Pull Request Summary

- [**Keyword:** what the change does, in up to 3 one-line bullets with up to 2 child bullets each, so it stays scannable.]
- [Give the full URL of each GitHub issue, Jira ticket or PR this names, and write "Closes #<number>" if it fixes a GitHub issue.]

**:thinking: Why Is This Change Needed?**

- [The business reason first, otherwise the technical one, in up to 3 bullets of one line each.]

## :mag: (Optional) Additional Details

- [If needed, add up to 3 one-line bullets of context a reviewer can't get from the code, such as a known limitation or planned follow-up.]

## :hammer_and_wrench: Type of PR Change

Choose one:

- [ ] :sparkles: **Feature**: Adds new functionality.
- [ ] :feather: **Trivial Change**: Minor change with minimal impact.
- [ ] :bug: **Bugfix**: Fixes an issue.
- [ ] :recycle: **Refactoring/housekeeping**: Restructures code or tidies repository.
- [ ] :book: **Documentation**: Adds or updates documentation.

---

## :eyes: Information for Reviewers

### :microscope: Testing: How Has This PR Been Tested?

[Add a numbered row for each check you ran yourself, not the automated PR tests, starting with what it proves, and keep each cell to two short lines. Put the row that proves the PR's main point first, and make each Purpose say how it supports the change. Write results in plain words, not codes or raw output, and for a whole test suite write "All tests pass (<total> passed)". Nothing to test? Delete the table and write "Nothing to test:" and why.]

| No. | Purpose | Test | Expected Result | Actual Result | Test Result |
|:---|:---|:---|:---|:---|:---|
| 1 | [What this test proves, in plain words that make sense without any context.<br>E.g., "Daily sales totals still match finance's report"] | [If a file is tested, write **File:** and its link, then **Test Description:** and the test, as an instruction.<br>E.g., "**File:** [orders.sql](<full GitHub URL>)<br>**Test Description:** Run on last week's data"] | [Describe what should happen] | [Describe what did happen] | [✅, or ❌ if the results differ] |
| 2 | [What this test would prove, readable on its own.<br>E.g., "Daily sales totals still hold over a full year"] | [Write **File:** and its link, if any, then **Test Description:** and the test you'd run, as an instruction.<br>E.g., "**File:** [orders.sql](<full GitHub URL>)<br>**Test Description:** Run on a year's data"] | [Describe what should happen] | [Describe why it wasn't tested] | ⏭️ |

### :traffic_light: Risk Level

If this change broke after merge, what harm would it do?

Choose one:

- [ ] 🟢 **Low-Risk**: Little: nobody else relies on what it changes. E.g., a README typo fix.
- [ ] 🟡 **Medium-Risk**: Some: others rely on it, but a revert fully undoes the harm. E.g., a new column or a fix to one model.
- [ ] 🔴 **High-Risk**: Lasting: a revert won't fully undo it, or it breaks others' work. E.g., a renamed column or sensitive data.

**[:scroll: ADR Needed?](https://github.com/paulf-999/template_git_repo/blob/main/docs/adr/adr_template.md)** (Architecture Decision Record)

[Medium- or High-Risk change? Consider adding an ADR for it, following the ADR guide in `docs/adr/README.md`, or write "ADR not needed:" and why.]
