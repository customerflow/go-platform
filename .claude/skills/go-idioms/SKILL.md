---
name: go-idioms
description: Idiomatic Go conventions - naming, zero values, receivers, control flow, declarations, slices and maps. Use when writing or reviewing any Go code in this repository.
---

# Idiomatic Go

The baseline for all Go code here. Tie-breakers, in order: this repository's existing code, Effective Go, the Go Code Review Comments wiki, the Google Go style guide.

The `go` directive in `go.mod` decides which language and standard-library features are available. Check it before using anything recent.

## Non-negotiable

- `gofmt` formats everything. Never hand-format, never argue with it.
- `go vet ./...` is clean.
- Every exported identifier has a doc comment that starts with its name (see `go-documentation`).

## Naming

- Packages: short, lowercase, one word, no underscores or mixedCaps. Never `util`, `common`, `helpers`, `misc`, `types`, `models`.
- No stutter: `user.Service`, not `user.UserService`; `store.New`, not `store.NewStore`.
- `MixedCaps` only. Initialisms keep one case: `ID`, `URL`, `HTTP`, `userID`, `httpClient`.
- Receivers: one or two letters, the same for every method of the type. Never `this` or `self`.
- Getters have no `Get` prefix: `u.Name()`, `u.SetName()`.
- One-method interfaces end in `-er`: `Reader`, `Validator`.
- Scope sets length: `i` in a three-line loop, `pendingInvoices` at package level.

## Shape of the code

- Return early. Keep the happy path at the left margin; no `else` after a `return`.
- Scope values tightly: `if err := f(); err != nil { ... }`.
- Accept interfaces, return concrete types.
- Make the zero value useful. Add a `New...` constructor only when an invariant needs it.
- No `init()` with side effects and no mutable package-level state. Pass dependencies explicitly.
- `panic` is for programmer errors and impossible states, never for expected failures.
- No naked returns except in very short functions.
- Prefer a typed parameter to `any`. Reach for generics only when they remove real duplication.
- `defer` cleanup next to the acquisition. Check the error from `Close` on anything you wrote to.

## Receivers

Use a pointer receiver when the method mutates the receiver, the type contains a `sync` primitive, or the struct is large. Otherwise a value receiver is fine. Do not mix both kinds on one type.

## Slices and maps

- A nil slice is a valid empty slice. Test emptiness with `len(s) == 0`.
- Preallocate when the size is known: `make([]T, 0, n)`.
- Copy at trust boundaries. Do not hand out or keep a caller's slice or map: use `slices.Clone` and `maps.Clone`.
- Map iteration order is random. Sort keys when output must be stable.

## Enumerations

```go
// Status is the lifecycle state of a job. The zero value is invalid on purpose,
// so an unset field is never mistaken for a real state.
type Status int

const (
	StatusUnknown Status = iota
	StatusPending
	StatusRunning
	StatusDone
)

func (s Status) String() string {
	switch s {
	case StatusPending:
		return "pending"
	case StatusRunning:
		return "running"
	case StatusDone:
		return "done"
	default:
		return "unknown"
	}
}
```

## Before you finish

Run `./scripts/verify.sh`. It runs `gofmt`, `go vet`, build, and tests with the race detector.

## Related skills

`go-error-handling`, `go-interfaces`, `go-struct-composition`, `go-context-concurrency`, `go-code-review`.
