# Engineering system architecture

How the agentic engineering system in this repository is put together, what it reuses from [customerflow/agentic-engineering](https://github.com/customerflow/agentic-engineering), and what was changed for Go.

This document describes the engineering system. The architecture of the Go platform itself is decided through `/design-architecture` and recorded in `docs/adr/`. So far that is the module layout in [ADR 0001](../adr/0001-module-initialisation.md).

## Components

- **Human Product Owner**: defines priorities and approves plans, merges, releases, and deployments.
- **Orchestrator**: decomposes work, delegates, tracks handoffs, and reports status.
- **Product Manager**: requirements and acceptance criteria.
- **Architect**: system design and technical decisions, recorded as ADRs.
- **Backend and Frontend Engineers**: implementation within explicit scopes.
- **QA**: independent verification.
- **Security**: defensive security review.
- **Code Reviewer**: independent diff review.
- **Git worktrees**: isolate concurrent writing tasks.
- **GitHub Actions**: repeatable CI gates.

## Layers

Each layer has one job. Higher layers depend on lower ones, never the reverse.

| Layer | Location | Job | Loaded |
|---|---|---|---|
| Operating instructions | `AGENTS.md`, imported by `CLAUDE.md` | Team behavior, workflow shape, approval gates, safety boundaries | Every session |
| Rules | `.claude/rules/` | Short standing rules: coding, testing, security, database | Every session |
| Agents | `.claude/agents/` | Eight roles with their own instructions and tool lists | When delegated to |
| Go engineering skills | `.claude/skills/go-*/` | How to do a kind of Go work well | When a task matches, or preloaded by an agent |
| Workflow skills | `.claude/skills/<verb>-*/` | A procedure with agent selection, validation, and approval gates | When invoked as a slash command |
| Guard hook and permissions | `.claude/hooks/`, `.claude/settings.json` | Deny or require approval for recognizable risky actions | Before every Bash, Edit, and Write call |
| Scripts | `scripts/` | One definition of "verified", and checks on this system | Called by skills, people, and CI |
| CI | `.github/workflows/` | The same scripts, on every pull request | On GitHub |
| Documents | `docs/engineering/`, `docs/adr/`, `docs/plans/` | Explanation, decisions, approved plans | Read on demand |

Instructions and skills tell an agent what it should do. Only the guard hook, the permission rules, and settings on the Git host stop an action. `security.md` states exactly which gate is enforced where.

## Repository structure

```text
.
├── AGENTS.md                    operating instructions (single source)
├── CLAUDE.md                    imports AGENTS.md; Claude Code specifics
├── README.md
├── CONTRIBUTING.md
├── LICENSE
├── .gitignore
├── .mcp.json.example            placeholder; MCP servers are enabled only after review
├── go.mod                       module path, Go version, and toolchain
├── .claude/
│   ├── settings.json            permission rules and hook registration
│   ├── agents/                  8 agent definitions
│   ├── hooks/                   guard.py, run-guard.sh
│   ├── rules/                   4 rule files
│   └── skills/                  18 Go engineering skills, 13 workflow skills
├── .github/
│   ├── PULL_REQUEST_TEMPLATE.md
│   └── workflows/ci.yml
├── docs/
│   ├── adr/                     architecture decision records
│   ├── plans/                   implementation plans and their approvals
│   └── engineering/             this system: architecture, agents, skills,
│       │                        workflows, security
│       ├── policies/            git, deployment, permissions
│       └── templates/           feature request, bug report
├── examples/                    worked examples of the workflow artifacts
├── internal/
│   └── buildinfo/               reports how the running binary was built
└── scripts/                     verify.sh, check-framework.sh, hook tests
```

## Coordination principles

Use sequential delegation for small work. Use parallel agents only when tasks have stable contracts and non-overlapping file ownership. The orchestrator remains accountable for integration, but cannot override human approval gates.

One writer per worktree. One owner per file or package at a time. Reviewers run in a forked context that has not seen the implementation conversation, so they judge the repository and not the author's account of it.

## What was reused from the source repository

| Source | Here | Adaptation |
|---|---|---|
| `CLAUDE.md` | `AGENTS.md`, imported by `CLAUDE.md` | Text kept. Go standards, the team table, and an explicit approval-gate list added. Moved to `AGENTS.md` so one file serves every agent tool. |
| `.claude/agents/` (8) | `.claude/agents/` (8) | Same eight names and responsibilities. Go-specific responsibilities added. Every agent now has an explicit tool list; writers preload Go skills. |
| `.claude/rules/` (4) | `.claude/rules/` (4) | Text kept; Go rules added to each. |
| `.claude/skills/` (6) | `.claude/skills/` (same 6) | `plan-feature`, `implement-feature`, `verify-change`, `review-change`, `cf-security-review`, `prepare-pr`. Change-set definition and approval gates kept verbatim. Go verification commands and skill references added. |
| `plan-template.md` | `.claude/skills/plan-feature/plan-template.md` | "Frontend changes" became "Consumer-facing surface". "Package and module impact" and "Additional approvals required" added. |
| `.claude/settings.json` | `.claude/settings.json` | Secret-file deny rules kept. Guard hook, destructive-command deny rules, approval `ask` rules, and a small allowlist of Go verification commands added. |
| `workflows/` (4) | `docs/engineering/workflows.md` and workflow skills | The four source workflows kept and turned into runnable skills where they were prose only (`/fix-bug`, `/refactor-code`, `/prepare-release`). |
| `policies/` (3) | `docs/engineering/policies/` | Text kept; Go and guard-hook specifics added. |
| `templates/feature-request.md` | `docs/engineering/templates/feature-request.md` | Kept. |
| `templates/pr-template.md` | `.github/PULL_REQUEST_TEMPLATE.md` only | The source kept two identical copies. One is kept. |
| `docs/ARCHITECTURE.md` | this file | Kept and extended. |
| `docs/SECURITY.md` | `docs/engineering/security.md` | Threat model and controls kept; enforcement matrix added. |
| `docs/GETTING_STARTED.md`, `docs/LOCAL_SETUP_CHECKLIST.md`, `docs/OPERATIONS.md` | `README.md`, `CONTRIBUTING.md` | Folded into the two documents people read first. |
| `scripts/check-framework.sh` | `scripts/check-framework.sh`, `scripts/check_framework.py` | Same checks, plus skills, tool lists, settings content, cross-references, hook tests, and a secret scan. |
| `.github/workflows/ci.yml` | `.github/workflows/ci.yml` | Framework job kept. Go job added. Actions pinned to commit IDs. |
| `.mcp.json.example`, `.gitignore` | same | `.gitignore` extended for Go. |

## What is new

The source repository has none of these. Each was built to the source's conventions.

- **Eighteen Go engineering skills** (`go-*`): the Go knowledge the agents apply.
- **Seven workflow skills**: `/design-architecture`, `/tdd-cycle`, `/fix-bug`, `/refactor-code`, `/security-audit`, `/write-docs`, `/prepare-release`.
- **Guard hook** (`.claude/hooks/guard.py`) with tests (`scripts/test_hooks.py`): the source documents approval gates; this enforces the recognizable ones.
- **`scripts/verify.sh`**: one verification gate for skills, people, and CI.
- **ADR and bug-report templates**, `docs/adr/`, `docs/plans/`.
- **`AGENTS.md`, `CONTRIBUTING.md`, `LICENSE`, `examples/`**.

## Deliberate differences from the requested layout

- **No `.claude/commands/`.** The source defines its slash commands as skills, and Claude Code now treats skills as commands. A command file with the same name as a skill is shadowed by the skill, so keeping both would create duplicates that silently do nothing. Every workflow is a skill and is invoked as `/name`.
- **`workflows/`, `policies/`, and `templates/` live under `docs/engineering/`**, not at the repository root as in the source. The root of a Go module is where packages go; keeping it clear avoids confusing engineering documents with Go packages.
- **`.claude/rules/` is kept** from the source although the requested layout did not list it. Claude Code loads it into every session.
- **`frontend-engineer` is kept, with its scope restated.** The platform has no browser UI today. On a platform, the front end is what its consumers touch: API contracts, CLI, exported package API, examples, and developer documentation. The identity and the contract-first split with the backend engineer are unchanged.

## Not included

No always-on server, custom agent dashboard, autonomous production deployment, production database access, custom vector memory, or custom orchestration backend. The Go module holds one package, `internal/buildinfo`, as [ADR 0001](../adr/0001-module-initialisation.md) specifies. There is no binary, and there are no database, authentication, HTTP, or Redis modules. Those begin in later, separately approved phases.
