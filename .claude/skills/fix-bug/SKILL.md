---
name: fix-bug
description: Bug fixing. Reproduce a defect, capture it in a failing regression test, apply the smallest safe fix, and verify and review it. Use when something behaves differently from its documented or intended behavior.
argument-hint: "<bug report, issue reference, or path to a report file>"
---

# Bug fix

Report: $ARGUMENTS

If the report is empty, ask for it before doing anything else.

## 1. Record

Write down expected behavior, actual behavior, environment (Go version, OS, commit), reproduction steps, and impact. Use `docs/engineering/templates/bug-report.md` as the shape. Separate what was observed from what is assumed. If the report describes a possible vulnerability, treat the details as sensitive: do not put exploit detail in commit messages or public issues, and involve the security-engineer agent from the start.

## 2. Reproduce

Reproduce the bug before changing code. If it cannot be reproduced, stop and report what was tried; do not fix by guessing.

## 3. Regression test

The implementation owner writes a test that fails because of the bug, and for no other reason. Run it and confirm the failure matches the report. The qa-engineer agent is read-only: it can specify the case and confirm the reproduction, but the owner writes the test.

## 4. Scope

Find the cause, not only the symptom. Check whether the same defect exists in sibling code paths.

Ask the architect agent to check scope if the fix touches data, API contracts, package boundaries, or security boundaries. Stop for human approval if the fix needs any of: a public API or wire-format change, a migration, a new dependency, or a change to authentication or authorization behavior.

## 5. Fix

Assign one implementation owner: the backend-engineer or the frontend-engineer agent, by which code owns the defect. Implement the smallest safe fix on a task branch. No unrelated refactoring; note other problems found and report them separately.

## 6. Validate

1. The regression test now passes.
2. `go test -race -count=1` on the affected packages passes.
3. Run `/verify-change`.
4. Run `/review-change`. Also run `/cf-security-review` when the bug or the fix touches input handling, authentication, authorization, tenant data, secrets, dependencies, or anything else on a security-sensitive path.
5. Resolve blocking findings and rerun the affected checks.

## 7. Hand over

Report the cause, the fix, the regression test, files changed, exact commands and results, and anything unverified. A human runs `/prepare-pr`, approves the merge, and approves any deployment.

The verification and review skills compare the branch against the repository's default branch. Pass a base ref when the fix targets another branch, for example `/review-change release/2.4`.

## Rules

- No fix without a reproduction and a regression test, unless a test is impossible; then say why and how the fix was verified instead.
- Do not weaken or delete a test to make the suite pass.
- Do not reproduce against production systems or with real customer data.
