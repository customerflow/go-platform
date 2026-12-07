# Coding standards

- Follow the target project's existing style, naming, layering, and dependency choices, and the decisions recorded in `docs/adr/`.
- Prefer simple, explicit, typed code and small functions.
- Go code is formatted by `gofmt` and clean under `go vet`. Follow `go-idioms`.
- Compose behavior from small types and small consumer-defined interfaces. No inheritance-style hierarchies, no package-level mutable state, no `init()` side effects.
- Keep decisions in pure functions and I/O at the edges. Pass `context.Context` first to anything that blocks.
- Default to `internal/`. Export a package or identifier only on purpose.
- Validate untrusted input at system boundaries.
- Handle errors intentionally; do not swallow them. Wrap with context, match with `errors.Is` and `errors.As`, and never `panic` for an expected failure.
- Avoid unrelated refactors and unnecessary dependencies. Standard library first; a new dependency needs human approval.
- Add tests for changed behavior and bug fixes.
- Update documentation when interfaces or operational behavior change. Every exported identifier has a doc comment.
