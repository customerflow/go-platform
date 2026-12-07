---
name: design-architecture
description: Architecture design. Have the architect inspect the system and produce a design with alternatives, recorded as a Proposed ADR in docs/adr/, without changing application code. Use for durable decisions - package boundaries, module layout, dependencies, storage, transport.
argument-hint: "<the decision or problem to design for>"
---

# Architecture design

Decision to make: $ARGUMENTS

If the decision is empty or too vague to state as a question, ask for it before doing anything else.

## Steps

1. Read `AGENTS.md`, `.claude/rules/`, the existing ADRs in `docs/adr/`, `go.mod` if present, and the code the decision touches. Note any earlier ADR this one would supersede.
2. Delegate the design to the architect agent, giving it the decision, the constraints you found, and the paths it should read. If requirements are unclear, ask the product-manager agent to state them first.
3. The architect:
   - maps the current state: packages, dependency direction, exported API, data and contracts involved;
   - proposes the smallest design that is compatible with what exists;
   - describes at least one real alternative and why it was not chosen;
   - states consequences for package and module structure, public API, security, performance, testing, migration, rollout, and rollback;
   - lists what needs human approval under `AGENTS.md`: new dependencies, `go.mod` changes, public API changes, authentication or authorization changes, migrations, infrastructure.
4. For designs that touch trust boundaries, credentials, or tenant data, ask the security-engineer agent to review the proposal before it is presented.
5. Write the result using every section of [adr-template.md](adr-template.md), found at `${CLAUDE_SKILL_DIR}/adr-template.md`. Set `Status` to `Proposed`.
6. Present the ADR, then ask whether to save it to `docs/adr/NNNN-<short-title>.md`, where `NNNN` is the next unused four-digit number in `docs/adr/`.

## Validation

Before presenting, check the design against the Go skills that apply: `go-package-architecture` (dependency direction, no cycles, `internal/` by default), `go-module-design` (compatibility, module boundaries), `go-interfaces`, and `go-dependency-management` (each proposed dependency answers the six questions). State which claims about the current system were verified by reading code or running `go list`, and which are assumptions.

## Rules

- Do not implement application code, create `go.mod`, or add dependencies. The only file this skill may create or change is the ADR under `docs/adr/`, and only after the user agrees to save it.
- Never set `Status` to `Accepted` on your own judgment. Record acceptance only when the user states in this conversation that the decision is accepted, with who accepted it and the date.
- An accepted ADR is not edited to change the decision. A new ADR supersedes it, and each links to the other.
- Do not design a greenfield replacement when an incremental change is sufficient.
- Stop once the ADR is presented. An accepted ADR is an input to `/plan-feature`; it does not authorize implementation.
