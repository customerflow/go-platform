# Examples

Worked examples for this repository.

## Today: engineering workflow artifacts

`examples/engineering/` shows what the planning workflow produces, filled in for a small hypothetical change, so that a first-time contributor can see the expected level of detail before writing their own.

| File | Shows | Produced by |
|---|---|---|
| [engineering/feature-request.example.md](engineering/feature-request.example.md) | A completed feature request | A person, from `docs/engineering/templates/feature-request.md` |
| [engineering/plan.example.md](engineering/plan.example.md) | A completed implementation plan in `Draft` | `/plan-feature` |

These files are illustrations. The change they describe has not been proposed, approved, or implemented, and nothing in them is a decision about this platform. The plan is `Draft` with no approval recorded, so `/implement-feature` refuses to run from it. Real plans live in `docs/plans/`.

## Later: runnable Go examples

Once the platform has packages, this directory will also hold small runnable programs that show how to use them, one directory per example, each buildable with `go build ./examples/...` and covered by `./scripts/verify.sh`. They are owned by the frontend-engineer agent (see `docs/engineering/agents.md`) and follow the `go-documentation` skill.

Short usage examples that belong next to the code are written as `Example` functions in the package's own `example_test.go`, not here.
