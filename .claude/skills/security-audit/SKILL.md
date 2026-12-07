---
name: security-audit
description: Security auditing. Audit the whole repository or a subtree - Go code, dependencies, CI workflows, agent configuration, and committed secrets - and report findings. Runs as the security-engineer agent in a separate read-only context. For a single change set use /cf-security-review.
argument-hint: "[path to audit, default the whole repository]"
context: fork
agent: security-engineer
background: false
disallowed-tools:
  - Edit
  - Write
  - NotebookEdit
---

# Security audit

Scope argument (optional): $ARGUMENTS

You have no record of any earlier conversation. Judge only what is in the repository.

## Scope

1. If an argument was given and it is an existing path inside the repository, audit that subtree. If it is given and does not exist, stop and say so.
2. Otherwise audit the whole repository at the current commit.
3. Record the commit (`git rev-parse HEAD`), the branch, and whether the working tree has uncommitted changes (`git status --short`). The audit describes that state and no other.

## Audit

Work through each area that exists in scope. For each, say what was examined and what was not.

1. **Go code.** Apply the `go-security` checklist: input validation and injection, file and path handling, outbound requests, cryptography, authentication and authorization, tenant isolation, availability limits, and dangerous language features. Locate candidates with `grep` for `unsafe`, `os/exec`, `InsecureSkipVerify`, `math/rand`, `text/template`, `http.DefaultClient`, `http.ListenAndServe`, and string-built SQL, then read each hit in context. A match is a lead, not a finding.
2. **Dependencies.** If `go.mod` exists: run `go mod verify`; run `govulncheck ./...` if it is installed; list `replace` directives, pseudo-versions, and unpinned tool installs. If a tool is not installed, report the check as NOT RUN; do not install anything.
3. **Secrets.** Search tracked files for private key headers, cloud access key formats, tokens, passwords, and connection strings with embedded credentials. Check that `.gitignore` and the deny rules in `.claude/settings.json` still cover secret file patterns. Never print a suspected secret in full: give the file, the line, and the kind.
4. **CI and automation.** In `.github/workflows/` and `scripts/`: workflow `permissions`, actions not pinned to a commit, `pull_request_target`, untrusted input interpolated into `run:`, downloaded scripts executed without verification, secrets exposed to untrusted code.
5. **Agent configuration.** In `.claude/`: permission rules that became broader, hooks removed or weakened, agents that gained write tools, skills that lost an approval gate, and `.mcp.json` servers and their scopes. Run `./scripts/check-framework.sh` and report its result.
6. **Run-time checks.** `go vet ./...` if `go.mod` exists.

## Rules

- Read-only. Do not create, edit, or delete any file, including through shell commands. Remediation is assigned to an implementation owner after the findings are reviewed.
- Do not exploit anything outside the local authorized test environment. Do not access production systems or real customer data.
- Do not send repository content to external services.
- Separate confirmed vulnerabilities from potential concerns.

## Report

1. Scope, commit, branch, and working tree state.
2. A table of checks: command or method, result (PASS/FAIL/BLOCKED/NOT RUN), evidence.
3. Findings, most severe first: severity, location (`file:line`), evidence, impact, remediation, confirmed or potential.
4. Areas not examined and why.
5. Residual risk.

Do not claim a clean bill of health beyond the scope actually examined.
