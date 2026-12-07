---
name: go-code-review
description: Go code review checklist and finding format - correctness, error handling, concurrency, API design, tests, documentation, severity levels. Use when reviewing a Go diff or preparing your own change for review.
---

# Go code review

The checklist the code-reviewer applies in `/review-change`, and that authors apply to their own diff before asking for review. `/review-change` defines *what* the change set is and how the review runs; this skill defines *what to look for*.

Review the diff and the code around it, not the author's summary. Read the call sites of anything whose behaviour changed.

## Order of attention

Spend effort where defects cost most.

### 1. Correctness and requirements

- Does the change do what the plan's acceptance criteria say, for every criterion?
- Boundaries: empty, nil, zero, one, many, maximum, negative, duplicate, unicode.
- Is existing behaviour preserved where the plan does not change it?
- Are exported API and wire-format changes backward compatible, or approved?

### 2. Errors (`go-error-handling`)

- Any ignored error, or one both logged and returned?
- Context added on return? `%w` only where the cause is part of the contract?
- Comparison with `errors.Is` / `errors.As`, not `==` or text?
- Could a typed nil be returned through an interface?
- Do internal details leak to callers or clients?

### 3. Concurrency (`go-context-concurrency`)

- Every goroutine: who stops it, who waits for it?
- Shared state protected? Lock held across I/O? Struct with a mutex copied?
- Blocking channel operations without a `ctx.Done()` case?
- `ctx` passed down, `cancel` deferred?
- Was the race detector run?

### 4. Security signals (`go-security`)

- Untrusted input reaching SQL, a command, a path, a template, or a URL?
- Authorisation and tenant scoping on new data access?
- Secrets or personal data in code, logs, errors, or tests?
- Missing timeouts or size limits?

Flag these and recommend `/cf-security-review`. A full security review is the security-engineer's job.

### 5. Design (`go-interfaces`, `go-struct-composition`, `go-package-architecture`)

- Does the dependency direction still point inward? Any new cycle risk?
- New interface: defined by the consumer, small, needed?
- New exported identifier: does it have to be exported?
- New package-level state or `init()` side effect?
- New dependency: was it approved?

### 6. Tests (`go-testing`)

- A test for each acceptance criterion and each fixed bug?
- Do assertions check behaviour, or only that the code ran?
- Error paths and boundaries covered?
- Any sleep, real clock, network, or order dependence?
- Was any test deleted, skipped, or loosened? Why?

### 7. Readability and documentation (`go-idioms`, `go-documentation`)

- Doc comments on new exported identifiers, accurate on changed ones?
- Names, early returns, no dead code, no commented-out code?
- Is the change minimal, without unrelated refactoring?

Formatting is `gofmt`'s job. Do not comment on style that tools enforce or that the repository does not specify.

## Checks a reviewer may run

Read-only commands only. The reviewer has no Edit or Write tool and must not create or change files through the shell.

```bash
git diff <starting-commit>     # the change set, as /review-change defines it
gofmt -l .                     # lists unformatted files without rewriting them
go vet ./...
go test -race -count=1 ./...
```

Report a test as passing only if you ran it yourself in this review.

## Findings

One finding per issue:

```text
[BLOCKING | NON-BLOCKING | NIT] path/to/file.go:42
What is wrong, in one sentence.
Why it matters: the concrete failure or cost.
Suggested fix: the smallest change that resolves it.
```

- **BLOCKING**: incorrect behaviour, a regression, data loss or corruption, a race, a security defect, a broken public contract, or a missing test for changed behaviour.
- **NON-BLOCKING**: a real improvement to maintainability or clarity that should not hold the change.
- **NIT**: a preference. Use sparingly.

## Verdict

End with **APPROVE** or **REQUEST CHANGES**, the reason, the requirement coverage (or a statement that no plan was given so it was not assessed), and what was *not* reviewed. Never approve with an unresolved blocking finding. A reviewer's approval is advice to the human who approves the merge, not a substitute for it.

## Related skills

`go-idioms`, `go-error-handling`, `go-context-concurrency`, `go-testing`, `go-security`.
