# Agents

Eight specialist agents, defined in `.claude/agents/`. Their names and responsibilities are those of the source system; their instructions are adapted for Go.

## Overview

| Agent | Role | Tools | Preloaded skills | Changes files |
|---|---|---|---|---|
| `orchestrator` | Coordinates the team and enforces gates | Agent (the seven others), Read, Grep, Glob, Bash, Edit, Write, Skill, TodoWrite | none | Plans, reports, integration |
| `product-manager` | Requirements and acceptance criteria | Read, Grep, Glob, Edit, Write | none | Requirement and product documents |
| `architect` | Design and ADRs | Read, Grep, Glob, Bash, Edit, Write, Skill | `go-package-architecture`, `go-module-design` | ADRs and design documents |
| `backend-engineer` | Go implementation behind the contract | Read, Grep, Glob, Bash, Edit, Write, Skill | `go-idioms`, `go-error-handling`, `go-testing` | Go code and tests |
| `frontend-engineer` | The consumer-facing surface | Read, Grep, Glob, Bash, Edit, Write, Skill | `go-idioms`, `go-documentation` | Go code, examples, documentation |
| `qa-engineer` | Independent verification | Read, Grep, Glob, Bash | `go-testing` | No |
| `security-engineer` | Security review | Read, Grep, Glob, Bash | `go-security` | No |
| `code-reviewer` | Independent diff review | Read, Grep, Glob, Bash | `go-code-review` | No |

No agent inherits every tool. No agent has a permission mode that skips prompts. The guard hook and the permission rules apply to every agent's tool calls, including those of agents started by other agents.

## The agents

### orchestrator

Leads a multi-step change: picks the workflow, delegates requirements and design, splits an approved plan into owned tasks, coordinates the two engineers, requests the three independent reviews, integrates on one branch, and writes the completion report. It does not write application code, and it never merges, tags, publishes, or deploys.

Use it for work that spans several agents. For a single bounded task, delegate straight to the specialist.

### product-manager

Turns a request into a problem statement, scope, non-goals, user stories, numbered testable acceptance criteria, and edge cases, and separates facts from assumptions and open questions. It has no shell and writes only requirement and product documents.

### architect

Maps the current system and proposes the smallest compatible design: package boundaries, dependency direction, interfaces and who owns them, contracts, migrations, rollout and rollback. It records durable decisions as ADRs through `/design-architecture`. It proposes dependencies, `go.mod` changes, and public API changes for approval; it does not make them.

### backend-engineer

Implements domain logic, services, persistence, migrations, and their tests in idiomatic Go, test-first where practical, inside the packages its task names. It owns build and verification tooling when a task assigns it.

### frontend-engineer

Owns what consumers of the platform touch: the HTTP contract as a client sees it, request and response types, error format, CLI flags and output, exported package API, runnable examples, and developer documentation. It owns the written contract; the backend-engineer owns the behavior behind it. If the repository gains a browser UI, that is this agent's as well.

The source system's frontend engineer built browser UI. This platform has none today, so the role is restated in platform terms. The identity, the contract-first split with the backend engineer, and the rules against inventing endpoints or leaking secrets to clients are unchanged.

### qa-engineer

Derives test cases from acceptance criteria, runs focused tests and `./scripts/verify.sh`, judges whether the tests assert behavior, and reports reproducible defects. Read-only: it specifies a missing test for the implementation owner to write.

### security-engineer

Reviews trust boundaries, authorization, tenant isolation, input handling, secrets, dependencies, CI, and agent configuration against the `go-security` checklist. Read-only. It runs `/cf-security-review` on a change and `/security-audit` on the repository.

### code-reviewer

Reviews the actual diff for correctness, regressions, error handling, concurrency, design, and test quality against the `go-code-review` checklist, and recommends approve or request changes. Read-only. Its recommendation is advice to the human who approves the merge.

## Read-only agents

`qa-engineer`, `security-engineer`, and `code-reviewer` list only `Read, Grep, Glob, Bash`. They have no Edit, Write, or Agent tool, and their instructions forbid changing files through the shell. Bash can still write files, so this is a guardrail, not a sandbox. `scripts/check-framework.sh` fails if one of them gains a write tool.

They can read any skill file directly, which is how they consult guidance beyond the skill they preload.

## Ownership

| Area | Owner |
|---|---|
| Requirements, acceptance criteria, product documentation | `product-manager` |
| ADRs (`docs/adr/`), design sections of plans | `architect` |
| Plans (`docs/plans/`), task breakdown, completion reports | `orchestrator` |
| Domain, service, persistence packages and their tests; migrations; `scripts/` when assigned | `backend-engineer` |
| Handlers and contracts, CLI, exported API, `examples/`, package documentation | `frontend-engineer` |
| Test results and defect reports | `qa-engineer` |
| Security findings | `security-engineer` |
| Review findings | `code-reviewer` |
| `.claude/`, `.github/`, `AGENTS.md`, `CLAUDE.md`, `docs/engineering/` | A human approves every change |

Each plan names the packages and files each task owns. During parallel work, an agent does not edit outside its task's scope.

## Using the agents

Start Claude Code in the repository root. The agents are available by name.

Delegate in plain language:

```text
Use the architect agent to map how configuration would be loaded and propose a package layout.
Have the qa-engineer run the tests for the packages changed on this branch.
```

Or run a workflow, which selects the agents for you:

```text
/plan-feature docs/requests/rate-limiting.md
/review-change docs/plans/rate-limiting.md
```

`/agents` lists the agents and shows each one's tools. To run a whole session as the coordinator, start Claude Code with `claude --agent orchestrator`; its tool list then also restricts which agents it may start to the seven specialists.

Keep concurrency modest: two to four coding workers at first. Increase only after measuring task success, review burden, context cost, and conflict rate.

## Changing an agent

An agent definition is a Markdown file with YAML front matter (`name`, `description`, `tools`, optional `skills`) followed by its instructions.

1. Changes under `.claude/` need human approval; the guard hook prompts for it.
2. Keep `name` equal to the file name, keep an explicit `tools` list, and give the agent the fewest tools its role needs.
3. Do not set `permissionMode`, and do not give a read-only agent Edit, Write, or Agent.
4. Run `./scripts/check-framework.sh`.
5. Update this document and the table in `AGENTS.md` in the same pull request.

Keep the team at eight. A new responsibility belongs in an existing agent or in a skill before it justifies a ninth role.
