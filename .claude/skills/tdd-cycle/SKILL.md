---
name: tdd-cycle
description: Test-driven development. Implement one behavior in Go with a strict red-green-refactor cycle - a failing test first, the smallest change to pass, then cleanup with tests green. Use when implementing a task from an approved plan or a small, well-defined behavior.
argument-hint: "<behavior to implement, or plan file and task>"
---

# Test-driven development cycle

Behavior: $ARGUMENTS

If the behavior is empty, ask for it. If it is not small enough to state as a handful of test cases, it needs `/plan-feature` first.

## Before starting

1. Confirm the current branch is a task branch, not `main`, `master`, or `release/*`.
2. Confirm scope: this implements an approved plan task, or a small change the user asked for directly. It does not create `go.mod`, add dependencies, or change public API without the approval those need.
3. Name the owner. One agent writes: the backend-engineer for domain, persistence, and service packages; the frontend-engineer for the consumer-facing surface.
4. Read the package being changed and its existing tests. Follow their conventions.

## Cases

List the test cases before writing any code: the success path, boundaries, invalid input, each error the behavior can return, and authorization or concurrency cases where they apply. When acceptance criteria exist, map each one to at least one case. The qa-engineer agent can derive this list; it is read-only and does not write the tests.

## Cycle

Repeat for one case at a time.

### Red

1. Write one test for the next case, table-driven if it extends an existing table (`go-testing`).
2. Run it: `go test ./path/to/pkg -run 'TestName' -count=1`.
3. **Watch it fail, and read the failure.** It must fail for the intended reason: the behavior is missing. A compile error because the function does not exist counts; add the minimal declaration so the failure becomes an assertion failure. A test that passes before the code exists is not testing the new behavior; fix the test.

### Green

4. Write the smallest change that makes the test pass. No behavior without a test asking for it.
5. Run the package's tests: `go test -race -count=1 ./path/to/pkg`. Everything passes, including the tests that passed before.

### Refactor

6. With tests green, improve names, remove duplication, and simplify, in the code and in the tests (`go-idioms`, `go-refactoring`). Change structure only, not behavior.
7. Run the package's tests again after each change.

Commit when a case, or a coherent group of cases, is green and clean.

## Validation

When all cases are done:

1. `./scripts/verify.sh` passes.
2. Every case listed at the start has a test, or a stated reason it does not.
3. New exported identifiers have doc comments (`go-documentation`).
4. Report: the cases and their tests, the exact commands run with results, files changed, and anything left unverified.

## Rules

- Never delete, skip, or weaken an existing test to reach green. If an existing test now fails, either the change is wrong or the requirement changed; find out which.
- Never write the implementation first and the test afterwards and call it this workflow.
- A flaky test is a defect. Diagnose it; do not retry it into passing.
- Tests use no real network, no real clock, and no shared database (`go-testing`).
- This skill does not merge, push, or open a pull request. Continue with `/verify-change` and the review skills.
