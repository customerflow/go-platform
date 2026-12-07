# Architecture decision records

One file per durable technical decision, written by `/design-architecture` from its template.

Record a decision here when it will constrain later work: package boundaries and layout, module structure, a new dependency, the choice of database, driver, router, or migration tool, a public API shape, a concurrency or error-handling convention.

## Conventions

- Files are named `NNNN-short-title.md`, numbered from `0001` in the order they are written.
- A new ADR is `Proposed`. Only a human decision makes it accepted, recorded with a name and date.
- An accepted ADR is not edited to change its decision. Write a new ADR that supersedes it, and link each to the other.
- An ADR records the alternatives that were considered and why they were not chosen.
- An accepted ADR is an input to `/plan-feature`. It does not authorize implementation.

## Index

| ADR | Decision | Status | Date |
|---|---|---|---|
| [0001](0001-module-initialisation.md) | Module initialisation: module path, Go version, and initial layout | Accepted | 2026-12-07 |
| [0002](0002-verification-tool-pinning.md) | Pin verification tools in a separate tools module | Accepted | 2026-12-07 |

The status is the status of the decision, not of its implementation. Each ADR file is the record; this index repeats its Status and Date lines.
