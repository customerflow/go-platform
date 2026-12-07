# Workflows

Ten engineering workflows. Each is started with a skill, names the agents that do each part, says how the result is validated, and stops at the approval gates in `AGENTS.md`.

| # | Workflow | Start with | Agents |
|---|---|---|---|
| 1 | [Feature development](#1-feature-development) | `/plan-feature`, then `/implement-feature` | All eight |
| 2 | [Technical planning](#2-technical-planning) | `/plan-feature` | orchestrator, product-manager, architect |
| 3 | [Architecture design](#3-architecture-design) | `/design-architecture` | architect, product-manager, security-engineer |
| 4 | [Test-driven development](#4-test-driven-development) | `/tdd-cycle` | backend-engineer or frontend-engineer, qa-engineer |
| 5 | [Bug fixing](#5-bug-fixing) | `/fix-bug` | one engineer, qa-engineer, architect, reviewers |
| 6 | [Refactoring](#6-refactoring) | `/refactor-code` | one engineer, architect, code-reviewer |
| 7 | [Security auditing](#7-security-auditing) | `/cf-security-review`, `/security-audit` | security-engineer |
| 8 | [Code review](#8-code-review) | `/review-change` | code-reviewer |
| 9 | [Documentation](#9-documentation) | `/write-docs` | frontend-engineer, product-manager, architect |
| 10 | [Release preparation](#10-release-preparation) | `/prepare-release` | orchestrator, qa-engineer, security-engineer, architect |

## Common rules

- Work happens on a task branch, never on `main`, `master`, or `release/*`.
- `./scripts/verify.sh` is the verification gate. `/verify-change` runs it and reports each check as PASS, FAIL, BLOCKED, or NOT RUN with evidence.
- "The change" is everything on the branch since it left its base branch, committed or not. `/verify-change`, `/review-change`, `/cf-security-review`, and `/prepare-pr` all compute it the same way and accept a plan file, a base ref, or both.
- A report states only what was actually run and observed.
- An agent never merges, tags, publishes, or deploys. A human approves the merge and separately approves any deployment.
- If safe parallelism is not available, work sequentially. Parallel work is never simulated.

## 1. Feature development

Capture, plan, approve, implement, verify, review, hand over.

1. Capture the request with `docs/engineering/templates/feature-request.md`.
2. Run `/plan-feature <request>` and save the plan to `docs/plans/` when asked.
3. **product-manager** defines user outcomes and acceptance criteria.
4. **architect** inspects current code and proposes the minimum compatible design. A durable decision becomes an ADR (workflow 3).
5. **orchestrator** creates task ownership, dependencies, package and file scopes, and test gates.
6. **Human** reviews the saved plan and records approval in it: `Status` set to `Approved`, and the "Plan approved" line ticked with a name and date.
7. **Human** runs `/implement-feature docs/plans/<name>.md`. It stops if the plan is not approved, and only a human can start it. **backend-engineer** and **frontend-engineer** implement their tasks, test-first where practical (workflow 4), in separate worktrees when working in parallel.
8. Run `/verify-change`, `/cf-security-review`, and `/review-change`, each with the plan file. **qa-engineer** checks each acceptance criterion.
9. Resolve blocking findings and rerun affected checks.
10. **Human** runs `/prepare-pr docs/plans/<name>.md`.
11. **Human** inspects diff, CI, and PR; human approves merge.
12. **Human** initiates and verifies deployment.

**Validation:** every acceptance criterion has a passing test; `./scripts/verify.sh` passes; no unresolved blocking finding from QA, security, or code review.

**Approval checkpoints:** plan approval, recorded in the plan file, before `/implement-feature`; each item the plan lists under "Additional approvals required" when its step is reached; human approval before merge; human approval before deployment.

## 2. Technical planning

Produce a reviewable plan without changing code. Use it for any non-trivial change, not only features.

1. Run `/plan-feature <request>`.
2. **product-manager**: scope, non-goals, numbered testable acceptance criteria.
3. **architect**: current state, proposed design, package and module impact, risks.
4. **orchestrator**: tasks with one owner each, dependencies, parallel boundaries, exact verification commands.
5. The plan is written from the template as `Draft` and presented. Save it to `docs/plans/` when asked.

**Validation:** every template section is filled or marked not applicable; acceptance criteria are testable; every task has an owner, a scope, and an acceptance check; assumptions and open questions are marked; items that need separate approval are listed.

**Approval checkpoint:** the plan stays `Draft` until a human approves it. No agent approves a plan on its own judgment.

## 3. Architecture design

Make and record a durable technical decision.

1. Run `/design-architecture <decision>`.
2. **architect** maps the current state, proposes the smallest compatible design, and describes at least one real alternative.
3. **product-manager** states requirements first if they are unclear. **security-engineer** reviews designs that touch trust boundaries, credentials, or tenant data.
4. The result is written from the ADR template as `Proposed`. Save it to `docs/adr/` when asked.

**Validation:** the design is checked against `go-package-architecture`, `go-module-design`, `go-interfaces`, and `go-dependency-management`; claims about the current system are marked verified or assumed; consequences, migration, and rollback are stated.

**Approval checkpoint:** a human accepts the ADR. An accepted ADR feeds `/plan-feature`; it does not authorize implementation. An accepted ADR is superseded by a new one, never edited to change the decision.

## 4. Test-driven development

Implement one behavior with a strict red-green-refactor cycle.

1. Run `/tdd-cycle <behavior>`.
2. List the cases first. **qa-engineer** can derive them from acceptance criteria; it does not write the tests.
3. One engineer writes: **backend-engineer** or **frontend-engineer**, by which code owns the behavior.
4. **Red**: write one test, run it, and watch it fail for the intended reason.
5. **Green**: the smallest change that passes, with the whole package's tests passing under `-race`.
6. **Refactor**: improve structure with tests green.
7. Repeat per case. Commit when a case is green and clean.

**Validation:** every listed case has a test; `./scripts/verify.sh` passes; new exported identifiers are documented. No existing test was deleted, skipped, or weakened.

**Approval checkpoints:** none of its own. It stops if the behavior needs a dependency, a `go.mod` change, or a public API change that is not already approved. Continue with `/verify-change` and the reviews.

## 5. Bug fixing

Reproduce, pin down with a test, fix minimally, verify.

1. Run `/fix-bug <report>`. Record expected and actual behavior, environment, reproduction steps, and impact, using `docs/engineering/templates/bug-report.md`.
2. Reproduce the bug before changing code.
3. The implementation owner writes a failing regression test. **qa-engineer** is read-only and specifies the case.
4. **architect** checks scope if data, API, package, or security boundaries are affected.
5. One owner, **backend-engineer** or **frontend-engineer**, implements the smallest safe fix.
6. Run the regression test, then `/verify-change`.
7. Run `/review-change`; include `/cf-security-review` for security-sensitive paths.
8. **Human** runs `/prepare-pr`, approves merge, and approves deployment.

**Validation:** the regression test failed before the fix and passes after it; affected packages pass with `-race`; `./scripts/verify.sh` passes; review has no blocking finding.

**Approval checkpoints:** stop if the fix needs a public API or wire-format change, a migration, a new dependency, or an authentication or authorization change. Then merge and deployment.

The verification and review skills compare the branch against the repository's default branch. Pass a base ref when the fix targets another branch, for example `/review-change release/2.4`.

## 6. Refactoring

Change structure, not behavior.

1. Run `/refactor-code <target and problem>`. State the maintainability or performance problem and a measurable goal.
2. Record existing behavior and baseline tests. The owner adds characterization tests where coverage is missing. Define explicit non-goals; no unrelated feature changes.
3. **architect** proposes incremental steps and a rollback approach when boundaries move.
4. One engineer refactors in small commits, preserving public behavior, with moves and edits in separate commits.
5. Run tests after each meaningful step.
6. Review API compatibility, performance, and migration implications. Run `/verify-change` and `/review-change`.
7. **Human** reviews and approves merge and deployment.

**Validation:** the baseline tests pass unchanged; the measurable goal is met, shown before and after; `./scripts/verify.sh` passes; **code-reviewer** treats any behavior change as blocking.

**Approval checkpoints:** stop if a step would change exported API, a wire format, a schema, or `go.mod`; that is a feature, and goes through workflow 2. A new package boundary is recorded through workflow 3.

## 7. Security auditing

Two scopes, one agent. Both run as **security-engineer** in a forked, read-only context.

| Scope | Command | When |
|---|---|---|
| One change set | `/cf-security-review [plan-file] [base-ref]` | Every feature, and any fix or refactoring on a security-sensitive path |
| The repository or a subtree | `/security-audit [path]` | Before a release, after a dependency or CI change, and periodically |

1. The scope, commit, and working tree state are recorded.
2. The `go-security` checklist is applied to Go code. Dependencies are checked with `go mod verify` and `govulncheck` when available. Tracked files are searched for secrets. CI workflows and `.claude/` are reviewed for widened permissions.
3. Findings are reported with severity, location, evidence, impact, and remediation, separating confirmed from potential.

**Validation:** every check is listed with its command and result, including checks that were not run and why; areas not examined are named; no clean bill of health is claimed beyond the scope examined.

**Approval checkpoints:** the security-engineer changes nothing. A human reviews the findings and assigns remediation to an implementation owner through workflow 5. Unresolved high-severity findings block merge and release.

Claude Code's built-in `/security-review` is separate and can be run as well.

## 8. Code review

An independent review of a change set by an agent that has not seen the implementation conversation.

1. Run `/review-change [plan-file] [base-ref]`.
2. **code-reviewer** establishes the change set and reads it with its call sites.
3. With a plan file, it checks each acceptance criterion. Without one, it says requirement coverage was not assessed.
4. It applies the `go-code-review` checklist in order: correctness, errors, concurrency, security signals, design, tests, readability.
5. It reports findings as BLOCKING, NON-BLOCKING, or NIT with file and line, and recommends APPROVE or REQUEST CHANGES.

**Validation:** the report names the base ref and starting commit; every finding has a location and a concrete failure; tests are reported as passing only if the reviewer ran them.

**Approval checkpoint:** the recommendation is advice. A human approves the merge. The implementation owner resolves blocking findings and the review is run again.

## 9. Documentation

Write or correct documentation and verify it against the code.

1. Run `/write-docs <subject>`.
2. Read the code, tests, ADRs, and plan to establish what is true.
3. Owner by document type: **frontend-engineer** for package documentation, examples, and API reference; **product-manager** for product-facing documentation; **architect** for ADRs through workflow 3; the agent that changed code for its doc comments.
4. Write following `go-documentation`. Change only documentation.
5. Validate, then run `/review-change` for anything beyond a small correction.

**Validation:** every command in the changed documentation was run or is marked not run; links and paths resolve; with a `go.mod`, `go vet` is clean and `go test -run Example ./...` passes; `./scripts/check-framework.sh` passes if engineering documents changed.

**Approval checkpoints:** changes to `AGENTS.md`, `CLAUDE.md`, `.claude/`, `.github/`, and `docs/engineering/` alter how every agent behaves; they need explicit human approval and their own pull request. Then merge.

## 10. Release preparation

Human controlled. Agents may prepare release notes, checklists, and deployment instructions. They must not execute production deployment.

1. **Human** runs `/prepare-release <version>`. Confirm release scope and target commit.
2. Verify CI, tests, security findings, and review status on the target commit. **qa-engineer** runs verification; **security-engineer** runs the security checks; **architect** proposes the version from the API changes.
3. Check migration plan, backups, compatibility, and rollback.
4. Generate release notes, changelog, and operational checklist.
5. **Human** verifies environment, credentials, approvals, and maintenance window.
6. **Human** creates and pushes the tag and initiates deployment using the organization's approved process.
7. **Human** verifies health checks, logs, metrics, and rollback criteria.
8. Record release outcome and follow-up issues.

**Validation:** every pre-release check in `go-release-management` is run on the exact target commit with its command and result; a failed or unrun check is reported as such; the version matches the nature of the changes.

**Approval checkpoints:** the version, the release itself, the tag, publishing, merging to a release branch, every migration, and every deployment are human decisions and human actions.

## Choosing a workflow

| The request is | Use |
|---|---|
| New capability or changed behavior | 1, which begins with 2 |
| "How should we approach this?" | 2 |
| A decision that will constrain later work | 3 |
| A small, well-defined behavior to implement | 4 |
| Something does not behave as intended | 5 |
| Code is hard to change or too slow, behavior is right | 6 |
| "Is this safe?" | 7 |
| "Is this change correct?" | 8 |
| Documentation is missing or wrong | 9 |
| Getting a version ready to ship | 10 |
