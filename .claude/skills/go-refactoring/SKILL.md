---
name: go-refactoring
description: Safe Go refactoring techniques - characterisation tests, small behaviour-preserving steps, moving and renaming packages, type aliases for gradual migration, breaking import cycles. Use when restructuring Go code without changing its behaviour.
---

# Refactoring Go code

Refactoring changes structure and leaves behaviour alone. The `/refactor-code` workflow sets the goal, the gates, and who does what; this skill is the technique.

## Ground rules

1. **Tests first.** If the code is not covered, write characterisation tests that pin down what it does today, including behaviour that looks wrong. Commit them before touching the structure.
2. **Small steps.** After every step the code compiles and the tests pass. Commit there.
3. **Structure and behaviour never change in the same commit.** If you find a bug, note it and fix it separately.
4. **A move is its own commit.** Moving a file and editing it in one commit hides the edit from the reviewer.
5. **No drive-by changes.** Nothing outside the stated goal: no reformatting, renaming, or tidying of unrelated code.
6. **Exported API outside `internal/` stays compatible**, or the change is not a refactoring and needs approval (see `go-module-design`).

## Tools

```bash
gofmt -l .                              # confirm nothing needs formatting before you start
gofmt -r 'oldName -> newName' -l .      # preview a syntactic rewrite (lists files, changes nothing)
gofmt -r 'oldName -> newName' -w ./pkg  # apply it
go vet ./... && go build ./...          # after every step
go test -race -count=1 ./...            # after every step
```

`gofmt -r` matches syntax, not types, so it renames every identifier with that name; read the diff. For type-aware renames across packages use the editor's `gopls` rename.

## Techniques

### Extract, then move

Extract a function or type inside the package first. Once it has a clean signature and tests, moving it to another package is mechanical.

### Introduce an interface at the consumer

To decouple package A from a concrete type in package B: declare in A the small interface A actually uses, accept that interface, and let `main` pass B's type. B does not change (see `go-interfaces`).

### Break an import cycle

A cycle between A and B means they share a concept or one calls back into the other. Either move the shared concept into a third package both import, or have the lower-level package declare an interface that the higher-level one satisfies. Do not merge the packages to make the error go away unless they really are one idea.

### Move a type gradually with an alias

A type alias lets old and new import paths name the *same* type, so callers migrate one at a time.

```go
// In the old package, after the type has moved to package billing.

// Invoice is an alias kept while callers migrate.
//
// Deprecated: Use [billing.Invoice].
type Invoice = billing.Invoice
```

Remove the alias in a later change, once nothing uses it.

### Replace package-level state

Turn a global into a field on a struct that is constructed in `main` and passed down. Do it one global at a time; keep a thin package-level wrapper only as long as callers remain.

### Change a signature

Add the new function beside the old, make the old one call the new one, migrate callers, then delete the old one. Each stage compiles.

## Verifying that behaviour is preserved

- The test suite from before the refactoring passes unchanged. A test that had to change is evidence that behaviour changed; justify each one.
- For performance-sensitive code, compare benchmarks before and after (see `go-performance`).
- For exported API, `go doc -all` output before and after should differ only where intended.

## Checklist

- [ ] Goal and non-goals are written down.
- [ ] Baseline tests existed or were added and committed first.
- [ ] Each commit is one step and passes `./scripts/verify.sh`.
- [ ] Moves and edits are in separate commits.
- [ ] No behaviour, public API, or wire format changed.
- [ ] No unrelated changes in the diff.

## Related skills

`go-package-architecture`, `go-interfaces`, `go-testing`, `go-code-review`.
