---
name: go-package-architecture
description: Go package layout and boundaries - cmd/ and internal/, dependency direction, composition root, avoiding import cycles. Use when adding, splitting, moving or reviewing packages.
---

# Go package architecture

How code is divided into packages inside one module. Module-level concerns (module path, versioning, public API promises) are in `go-module-design`.

The concrete layout of this repository is decided by the architect and recorded as an ADR in `docs/adr/` (see `/design-architecture`). Read the ADRs and the existing tree first. This skill gives the principles the layout must satisfy.

## Principles

1. **A package is one idea.** You can say what it provides in one sentence, and its name is that idea. If the sentence needs "and", split it.
2. **Organise by capability, not by layer.** `internal/billing`, `internal/tenant` rather than `internal/models`, `internal/services`, `internal/controllers`.
3. **Dependencies point inward.** Domain packages import no transport, storage, or framework package. Adapters (HTTP, SQL, queues) import the domain, never the reverse.
4. **The consumer defines the interface.** A domain package declares the small interface it needs; an adapter package implements it (see `go-interfaces`).
5. **`main` is the composition root.** `cmd/<binary>/main.go` reads configuration, constructs dependencies, wires them, and manages lifecycle. It holds no business logic.
6. **Default to `internal/`.** Anything outside `internal/` is public API that other modules may import and that must stay compatible. Export a package only on purpose.
7. **No import cycles, ever.** A cycle means the boundary is wrong: extract the shared concept, or invert the dependency with an interface. Do not paper over it with a grab-bag package.
8. **Start flat.** Add a directory level only when a package has grown a second idea.

## Illustrative shape

Not a prescription and not yet created; the ADR decides.

```text
cmd/<binary>/main.go          composition root
internal/<capability>/        domain types, logic, and the interfaces it needs
internal/<capability>/<impl>/ an adapter, named for what it is (postgres, httpapi)
internal/platform/<concern>/  cross-cutting technical packages
```

## Smells

- A package everything imports that keeps growing (`types`, `common`, `shared`).
- Domain code importing `net/http` or `database/sql`.
- Exported identifiers that exist only so another package can reach inside.
- Package-level variables used to pass state between packages.
- Tests that need half the repository wired up to run.

## Adding or changing a package

1. Write the one-sentence purpose. It becomes the package comment in `doc.go`.
2. List who will import it and what it will import. Check the direction against principle 3.
3. Keep the exported surface minimal; unexport by default.
4. Add tests in the same change.
5. If the change creates a new top-level directory, a new public (non-`internal`) package, or moves a package boundary, it is an architecture decision: route it through the architect and record it.

## Inspecting the current structure

```bash
go list ./...                                              # every package
go list -f '{{.ImportPath}}: {{join .Imports " "}}' ./...  # direct imports per package
go list -deps ./cmd/... | grep "$(go list -m)"             # what a binary pulls in
go build ./...                                             # reports "import cycle not allowed"
```

## Related skills

`go-module-design`, `go-interfaces`, `go-struct-composition`, `go-refactoring`.
