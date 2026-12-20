<!-- version: 1.0.1 -->
<!-- created: 2026-12-18 -->
<!-- updated: 2026-12-20 -->
# 📜 Architecture Decision Records (ADRs)

For anyone contributing to a repo made from this template: what an architecture decision record (ADR) is and how to add one.

> [!NOTE]
> An ADR helps a team reach consensus on a decision, and keeps an audit trail of the decisions made and why.

## 📄 ADR Template

- 📄 **Template:** start each new ADR from [`adr_template.md`](adr_template.md), following the steps under How to Add One below.

## ❓ What Is an ADR?

A short page that records one lasting decision and why it was made. It sits beside the code, so the reason outlives the PR.

- 🧱 **Covers:** any choice that's costly to reverse or that others must follow, not just system design.
- 💡 **Why Bother:** newcomers can see why a rule exists, and settled questions aren't reopened without new facts.
- 🚫 **Not:** a how-to guide, a build plan or a changelog.

## 🧭 When to Write One

- ✅ **Write One:** for a rule or design others must follow, such as a CI check or a repo convention.
- 🔴 **High-Risk PRs:** a CI check fails a high-risk PR unless its description links an existing ADR in [`log/`](log/) or has a line starting `ADR not needed:` with a reason.
- ⏭️ **Skip It:** for a one-off fix, or a choice that only affects your own PR.

## ✍️ How to Add One

1. Copy [`adr_template.md`](adr_template.md) into [`log/`](log/) and follow the steps at its top.
2. Pick Status and Risk Level from the table below; a test rejects other values.
3. To replace an ADR, write a new one. Once accepted, an ADR's text isn't edited, so the record stays as it was agreed; only its Status changes, to `superseded by NNNN`.

| Field | Values | Meaning |
|---|---|---|
| 🚦 Status | `proposed`, `accepted`, `superseded by NNNN` | Open, in force, or replaced |
| 🎚️ Risk Level | `low-risk`, `medium-risk`, `high-risk` | How lasting the harm is if the decision proves wrong, as the [PR template](../../.github/pull_request_template.md) defines |

## 🗂️ Records

Every ADR is listed in the [ADR log](log/README.md).
