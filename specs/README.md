# Specifications — WiFi Pineapple AI-Enablement

Spec-driven development (SDD) artifacts for this project. The flow is always:

```
constitution.md          # governing principles (apply to every feature)
   └── <NNN-feature>/
         spec.md          # WHAT & WHY   — requirements, user stories, EARS criteria
         plan.md          # HOW          — architecture, decisions, data/interfaces
         tasks.md         # STEPS        — ordered, testable work items + status
```

A feature starts life as `spec.md`. Only once the spec is agreed is a `plan.md`
written; only once the plan is agreed are `tasks.md` derived and executed. Changes
to a shipped feature re-enter at the earliest affected layer (usually `spec.md`).

## Features
| # | Feature | Status | Folder |
|---|---|---|---|
| 001 | Device readiness (inventory + tool/footprint upgrades) | ✅ Implemented & verified | [`001-device-readiness/`](001-device-readiness/) |
| 002 | MCP server for agent tool access | ✅ Implemented & verified | [`002-mcp-server/`](002-mcp-server/) |

New work gets the next number (`003-…`) and the same three files.

## How these specs relate to the working documents
These specs are the *authoritative* statement of intent and acceptance. The
narrative working documents and evidence remain in the repo root and are
referenced from each spec:

| Spec artifact | Working document(s) |
|---|---|
| 001 spec/plan/tasks | [`wp-upgrades-2026.md`](../wp-upgrades-2026.md), [`REPORT.md`](../REPORT.md), `scan-*.txt`, `SCAN_PLAN.md` |
| 002 spec/plan/tasks | [`wp-mcp-server-2026.md`](../wp-mcp-server-2026.md), [`mcp-server/`](../mcp-server/), [`docs/tools/`](../docs/tools/) |

## EARS notation (used for all acceptance criteria)
EARS = *Easy Approach to Requirements Syntax*. Every criterion uses one template so
it is unambiguous and testable:

| Pattern | Template | Use for |
|---|---|---|
| Ubiquitous | *The system shall `<response>`.* | An always-true property |
| Event-driven | *When `<trigger>`, the system shall `<response>`.* | A response to an event |
| State-driven | *While `<state>`, the system shall `<response>`.* | Behaviour during a state |
| Unwanted | *If `<condition>`, then the system shall `<response>`.* | Error / abuse handling |
| Optional | *Where `<feature is present>`, the system shall `<response>`.* | Conditional capability |

Each criterion is tagged `AC-<feature>.<n>` and is traceable to a task in
`tasks.md` and to the evidence that verified it.

## Status vocabulary
- **Draft** — being written, not yet agreed.
- **Approved** — agreed; implementation may proceed.
- **Implemented & verified** — built, deployed where applicable, and independently
  checked against acceptance criteria.
- **Superseded** — replaced by a later spec (linked).

## Conventions
- Device: Hak5 WiFi Pineapple Mark VII, `root@192.168.68.50` (uplink) /
  `172.16.42.1` (management). OpenWrt 21.02.1, MIPS `mipsel_24kc`, Python 3.9.7.
- Dates are absolute (ISO `YYYY-MM-DD`).
- "The device" means the Pineapple; "the repo" means this directory on the
  operator's PC.
