---
name: go-module-design
description: Go module design - go.mod, module path, go and toolchain directives, semantic import versioning, public API stability. Use when creating or changing a module, its path, or its exported API.
---

# Go module design

A module is the unit of versioning and distribution. How packages are arranged inside it is in `go-package-architecture`; adding and updating requirements is in `go-dependency-management`.

## Approval gate

These change what every consumer and every build sees. Stop and get explicit human approval before any of them:

- Creating a `go.mod` (this repository's module-initialisation phase is separately approved).
- Changing the module path.
- Raising the `go` directive or adding/changing a `toolchain` directive.
- Adding a second module to the repository.
- Any breaking change to an exported API outside `internal/`.

## Rules

- **One module at the repository root** unless there is a demonstrated need to version something independently. Extra modules cost: per-module tags (`sub/v1.2.3`), cross-module `replace` juggling, and slower changes.
- **Module path is the repository URL.** From major version 2, the path ends in `/vN` and so does every import of it.
- **Semantic versioning.** `v0.x` promises nothing. From `v1.0.0`, exported API is a compatibility promise: add, never remove or change.
- **`go` directive is the minimum language version** consumers need. Raise it only for a feature you actually use. It also selects language semantics, so a bump can change behaviour.
- **`internal/` is the compatibility boundary.** Whatever is outside it is public API, whether you meant it or not.
- **`go.work` is local.** Use a workspace to develop several modules together; do not commit it.
- **No committed `replace` directives** on the main branch except with a recorded reason.
- **Development tools are tracked in `go.mod`** with `tool` directives (Go 1.24+), so everyone runs the same version through `go tool <name>`.

## Keeping an exported API compatible

Allowed in a minor release: new packages, new exported functions/types/methods on concrete types, new fields on structs that callers do not compare or construct positionally.

Breaking, needs a major version: removing or renaming anything exported, changing a signature, adding a method to an exported interface, changing documented behaviour.

Techniques that leave room to evolve:

- Take an options struct or functional options rather than a long parameter list (see `go-functional-programming`).
- Return concrete types; keep exported interfaces small, or do not export them.
- Mark replaced API with a `// Deprecated:` paragraph and keep it working.
- A bad published version cannot be deleted. Publish a fix and add a `retract` directive.

## Commands

```bash
go mod tidy          # sync go.mod/go.sum with the imports; review the diff
go mod verify        # downloaded modules match go.sum
go list -m all       # the resolved build list
go mod why -m <mod>  # why a module is required
go mod graph         # full requirement graph
```

## Checklist

- [ ] The change is approved if it hits the gate above.
- [ ] `go mod tidy` leaves no diff.
- [ ] No new public package or exported identifier that could have stayed in `internal/`.
- [ ] Exported API changes are additive, or the major version changes.
- [ ] `./scripts/verify.sh` passes.

## Related skills

`go-package-architecture`, `go-dependency-management`, `go-release-management`.
