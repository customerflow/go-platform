---
name: refactor-code
description: Refactoring. Restructure Go code toward a stated, measurable goal in small behavior-preserving steps with tests green throughout. Use when improving maintainability or performance without changing what the code does.
argument-hint: "<the code to refactor and the problem with it>"
---

# Refactoring

Target: $ARGUMENTS

If the target or the problem is empty, ask for it before doing anything else.

## 1. Goal

State the maintainability or performance problem and a measurable goal: an import cycle removed, a package split along a named boundary, a function below a complexity or length threshold, allocations per call reduced by a stated amount. "Clean up" is not a goal.

Define explicit non-goals. No feature changes, no behavior changes, nothing outside the target.

## 2. Baseline

1. Confirm the branch is a task branch and the working tree is clean.
2. Run `./scripts/verify.sh` and record the result. Do not start from a failing baseline.
3. Record existing behavior. Where the target is not covered by tests, the implementation owner writes characterization tests first and commits them (`go-refactoring`).
4. For a performance goal, record a benchmark baseline (`go-performance`).

## 3. Plan

Ask the architect agent to propose incremental steps and a rollback approach when the refactoring moves package boundaries, changes dependency direction, or touches exported API. A new package boundary or a new public package is an architecture decision: record it with `/design-architecture`.

Stop for human approval if any step would change exported API outside `internal/`, a wire format, a database schema, or `go.mod`. That is no longer a refactoring; plan it with `/plan-feature`.

## 4. Execute

Assign one implementation owner. Follow `go-refactoring`:

- One step at a time. After each step the code compiles and the tests pass.
- Small commits. Moves and edits in separate commits.
- Run `go build ./... && go test -race -count=1 ./...` for the affected packages after each meaningful step.
- If a test must change, stop and justify it: a changed test is evidence of a changed behavior.

## 5. Validate

1. The baseline tests pass unchanged.
2. `./scripts/verify.sh` passes.
3. The measurable goal is met; show the before and after.
4. For performance goals, compare benchmarks with enough runs to be meaningful.
5. Review API compatibility, performance, and migration implications.
6. Run `/verify-change` and `/review-change`. The reviewer is told this is a refactoring, so any behavior change is a blocking finding.

## 6. Hand over

Report the goal and whether it was met, the steps taken, files changed, exact commands and results, and anything deliberately left alone. A human runs `/prepare-pr` and approves the merge and any deployment.

## Rules

- Structure and behavior never change in the same commit. A bug found on the way is reported and fixed separately with `/fix-bug`.
- No destructive Git commands to recover from a bad step. Revert with a new commit, or return to the last good commit on a new branch.
