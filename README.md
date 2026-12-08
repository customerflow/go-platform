# CustomerFlow Go Platform

The Go platform for CustomerFlow, developed by a team of eight specialized AI agents running in Claude Code, with a human approving every plan, merge, release, and deployment.

## Status

**Phase 2: module initialisation.** This repository contains the agentic engineering system (agents, skills, workflows, guardrails, CI, and documentation) and the Go module `github.com/customerflow/go-platform`. The module has one package, `internal/buildinfo`, which reports how a binary was built. It has no binary and no dependency. The module path, Go version, and initial layout are recorded in [ADR 0001](docs/adr/0001-module-initialisation.md). Each area of the platform is a later phase, started only after human approval.

The engineering system is adapted from [customerflow/agentic-engineering](https://github.com/customerflow/agentic-engineering). What was reused and what changed for Go is recorded in [docs/engineering/architecture.md](docs/engineering/architecture.md).

## Operating model

- **Runtime:** Claude Code on Ubuntu Linux.
- **Language:** Go.
- **Team:** Orchestrator, Product Manager, Architect, Backend Engineer, Frontend Engineer, QA Engineer, Security Engineer, Code Reviewer.
- **Isolation:** Git worktrees for parallel work; one branch/worktree per implementation task.
- **Release policy:** Agents may prepare commits and pull requests, but a human must approve merges and all deployments.
- **Default safety:** No production credentials, no production database access, no unattended deployment, no destructive operations, no force pushes.

This repository does not grant Claude Code access to GitHub, databases, or other services. Configure and approve integrations separately.

## Installation

```bash
# 1. Prerequisites
sudo apt update
sudo apt install -y git curl jq python3

# 2. Go. The required version is the one named in this repository's go.mod,
#    on its toolchain line. Install it from https://go.dev/dl/ and confirm:
go version

# 3. Claude Code, using Anthropic's current official installer.
#    Follow: https://code.claude.com/docs/en/overview
#    Do not use an unverified third-party installer.

# 4. Clone
git clone https://github.com/customerflow/go-platform.git
cd go-platform

# 5. Read the policies before use
less AGENTS.md
less docs/engineering/security.md

# 6. Check the engineering system
./scripts/check-framework.sh

# 7. Authenticate and start Claude Code in the repository root
claude
```

`python3` is required: the guard hook that enforces approvals runs on it, and blocks tool calls if it is missing. `jq` is used by people inspecting hook output, not by the system itself.

For a first session, start read-only:

```text
Read AGENTS.md and docs/engineering/workflows.md.
Inspect this repository without changing files.
Explain the operating model, the approval gates, and the first-run checklist.
```

## The agent team

| Agent | Does | Changes files |
|---|---|---|
| `orchestrator` | Coordinates the team, splits plans into tasks, enforces gates | Plans and reports |
| `product-manager` | Requirements, scope, acceptance criteria | Requirement documents |
| `architect` | Package and module design, contracts, ADRs | ADRs |
| `backend-engineer` | Go domain, service, and persistence code with tests | Yes |
| `frontend-engineer` | The consumer-facing surface: API contracts, CLI, exported API, examples, documentation | Yes |
| `qa-engineer` | Independent verification against acceptance criteria | No |
| `security-engineer` | Security review | No |
| `code-reviewer` | Independent review of the diff | No |

Delegate by name ("use the architect agent to..."), or run a workflow and it selects the agents. Details: [docs/engineering/agents.md](docs/engineering/agents.md).

## Skills

31 skills in `.claude/skills/`.

- **18 Go engineering skills** (`go-idioms`, `go-package-architecture`, `go-module-design`, `go-functional-programming`, `go-struct-composition`, `go-interfaces`, `go-error-handling`, `go-context-concurrency`, `go-database-architecture`, `go-http-api`, `go-testing`, `go-security`, `go-performance`, `go-documentation`, `go-dependency-management`, `go-code-review`, `go-refactoring`, `go-release-management`). Claude loads them when a task matches; agents preload the ones central to their role.
- **13 workflow skills**, invoked as slash commands.

Details: [docs/engineering/skills.md](docs/engineering/skills.md).

## Workflows

| Workflow | Command |
|---|---|
| Feature development | `/plan-feature`, then `/implement-feature` |
| Technical planning | `/plan-feature` |
| Architecture design | `/design-architecture` |
| Test-driven development | `/tdd-cycle` |
| Bug fixing | `/fix-bug` |
| Refactoring | `/refactor-code` |
| Security auditing | `/cf-security-review` (a change), `/security-audit` (the repository) |
| Code review | `/review-change` |
| Documentation | `/write-docs` |
| Release preparation | `/prepare-release` |

Supporting commands: `/verify-change` runs the verification gate, and `/prepare-pr` drafts a pull request.

### First feature

1. Write the request using `docs/engineering/templates/feature-request.md`.
2. Start Claude Code in the repository root.
3. Run `/plan-feature <request>`, and save the plan to `docs/plans/` when asked.
4. Review the saved plan and record your approval in it: set `Status` to `Approved` and tick the "Plan approved" line with your name and date.
5. Run `/implement-feature docs/plans/<name>.md` yourself. It stops if the plan is not approved, and Claude cannot start it on its own.
6. Run `/verify-change`, `/cf-security-review`, and `/review-change`, each with the plan file.
7. Inspect the complete diff and test output yourself.
8. Run `/prepare-pr docs/plans/<name>.md`.
9. A human reviews and merges the PR.
10. A human initiates and verifies deployment.

All ten workflows, with agents, validation, and approval gates: [docs/engineering/workflows.md](docs/engineering/workflows.md). Worked examples of a request and a plan: [examples/](examples/README.md).

## Human approval

Agents stop and ask before: Git merges; any change to `main`, `master`, or `release/*`; deployments; shared database migrations; destructive operations; changes to `.claude/`, `.github/`, and infrastructure configuration; creating or changing `go.mod` and dependencies; public API and authorization changes; and releases.

Agents never: force push, run destructive Git commands, bypass verification, deploy to production, run production migrations, read secret files, or write secrets into the repository.

A guard hook and permission rules enforce the recognizable parts of this. They are guardrails, not a security boundary. [docs/engineering/security.md](docs/engineering/security.md) states what is enforced where, and what a repository administrator still has to configure on GitHub.

## Repository layout

```text
AGENTS.md            operating instructions for every agent
CLAUDE.md            imports AGENTS.md; Claude Code specifics
CONTRIBUTING.md      development procedures
go.mod               module path, Go version, and toolchain
.claude/             agents, skills, rules, hooks, settings
.github/             CI workflow and pull request template
docs/engineering/    architecture, agents, skills, workflows, security, policies, templates
docs/adr/            architecture decision records
docs/plans/          implementation plans and their approvals
examples/            worked examples
internal/            Go packages; so far internal/buildinfo
scripts/             verification and framework checks
```

## Commands

```bash
./scripts/verify.sh            # gofmt, go mod checks, go vet, go build, go test -race
./scripts/check-framework.sh   # validates the engineering system, the guard hook, and scans for secrets
```

## Documentation

- [AGENTS.md](AGENTS.md): operating instructions and approval gates
- [CONTRIBUTING.md](CONTRIBUTING.md): setup checklist and development procedures
- [docs/engineering/architecture.md](docs/engineering/architecture.md): how the system is built and what came from the source repository
- [docs/engineering/agents.md](docs/engineering/agents.md): the eight agents
- [docs/engineering/skills.md](docs/engineering/skills.md): the skills and how to write one
- [docs/engineering/workflows.md](docs/engineering/workflows.md): the ten workflows
- [docs/engineering/security.md](docs/engineering/security.md): threat model, approvals, enforcement

## Important

- Claude's reports are not proof that a command succeeded. Inspect command output and CI results.
- Use a separate, non-privileged OS account or container for untrusted repositories where practical.
- Never paste API keys, private keys, passwords, customer data, or production secrets into prompts.
- The deny rules and the guard hook are guardrails, not a complete security boundary.
- Review permissions and tool names against the installed Claude Code version before changing them.

## Open items

These need a human decision or a repository administrator. None can be settled from inside the repository.

- **License.** `LICENSE` is a placeholder that reserves all rights. This repository is public; choose the license deliberately.
- **Branch protection, code owners, and environments** on GitHub, listed in [docs/engineering/security.md](docs/engineering/security.md).
- **Security contact** for private vulnerability reports.

## License

Copyright (c) 2026 CustomerFlow. All rights reserved. See [LICENSE](LICENSE) and the open item above.
