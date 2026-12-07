# Implementation plans

One file per planned change, written by `/plan-feature` from its template.

## Lifecycle

| Status | Set by | Meaning |
|---|---|---|
| Draft | `/plan-feature` | Written and presented. Not yet approved. |
| Approved | A human decision | `/implement-feature` may run. The "Plan approved" line carries a name and a date. |
| In progress | `/implement-feature` | Implementation has started. |
| Complete | A human, after merge | Kept as the record of what was built and why. |

An agent never approves a plan on its own judgment. It records an approval only when the human has stated it in the conversation, and the guard hook asks the human to confirm any edit that records one.

Plan approval covers the plan. Items listed under "Additional approvals required" are each approved when their step is reached.

Name files `<short-feature-name>.md`. Durable design decisions go in `docs/adr/` and are linked from the plan.
