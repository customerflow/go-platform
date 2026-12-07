# Skills

A skill is a directory under `.claude/skills/` with a `SKILL.md`: YAML front matter that says what the skill is for, then instructions. Claude Code keeps every skill's description in context and loads the full text when a task matches or when someone types a slash followed by the skill's name.

This repository has 31 skills in two groups, and no skill repeats another's content.

- **Go engineering skills** (`go-*`): how to do a kind of Go work well. Reference material.
- **Workflow skills**: a procedure with steps, agent selection, validation, and approval gates. These are the slash commands.

A workflow skill says *what happens in what order and who does it*. It points to the Go skills for *how to do each step well*. `/review-change` defines the change set and the review procedure; `go-code-review` is the checklist it applies.

## Go engineering skills

| Skill | Use when | Preloaded by |
|---|---|---|
| `go-idioms` | Writing or reviewing any Go code: naming, zero values, receivers, control flow | `backend-engineer`, `frontend-engineer` |
| `go-package-architecture` | Adding, splitting, or moving packages; dependency direction; `internal/` | `architect` |
| `go-module-design` | Creating or changing `go.mod`, the module path, versions, or exported API | `architect` |
| `go-functional-programming` | Pure functions, closures, functional options, middleware, generics, iterators | |
| `go-struct-composition` | Designing struct types: embedding or fields, decorators, dependency injection | |
| `go-interfaces` | Introducing or changing an interface; fakes for tests | |
| `go-error-handling` | Returning, wrapping, matching, and translating errors | `backend-engineer` |
| `go-context-concurrency` | Goroutines, channels, mutexes, cancellation, graceful shutdown | |
| `go-database-architecture` | Persistence boundaries, transactions, migrations, tenant isolation | |
| `go-http-api` | HTTP handlers, routing, middleware, validation, clients, timeouts | |
| `go-testing` | Tests, fakes, fuzzing, the race detector, benchmarks | `backend-engineer`, `qa-engineer` |
| `go-security` | Untrusted input, credentials, crypto, authorization, supply chain | `security-engineer` |
| `go-performance` | Profiling and improving latency, throughput, CPU, or memory | |
| `go-documentation` | Doc comments, runnable examples, README, changelog | `frontend-engineer` |
| `go-dependency-management` | Before `go get`: evaluating, adding, upgrading, removing dependencies | |
| `go-code-review` | Reviewing a Go diff; the finding format and severity levels | `code-reviewer` |
| `go-refactoring` | Restructuring without changing behavior | |
| `go-release-management` | Versions, changelog, pre-release checks, reproducible builds | |

Each skill ends with a checklist and a list of related skills. Several depend on the Go version: they name the release a feature arrived in, and the `go` directive in `go.mod` decides what is available.

`go-database-architecture` and `go-http-api` are guidance for later phases. They do not authorize creating those modules.

## Workflow skills

| Command | Arguments | Started by | Runs as | May change |
|---|---|---|---|---|
| `/plan-feature` | Request, issue, or request file | Anyone | Main session, delegating to `product-manager` and `architect` | One plan file in `docs/plans/`, after you agree |
| `/implement-feature` | Path to an approved plan | **Human only** | Main session, delegating to the engineers | Code on a task branch |
| `/verify-change` | `[plan-file] [base-ref]` | Anyone | Main session | Nothing |
| `/review-change` | `[plan-file] [base-ref]` | Anyone | `code-reviewer`, forked, read-only | Nothing |
| `/cf-security-review` | `[plan-file] [base-ref]` | Anyone | `security-engineer`, forked, read-only | Nothing |
| `/prepare-pr` | `[plan-file] [base-ref]` | **Human only** | Main session | Nothing; drafts title and body |
| `/design-architecture` | The decision to make | Anyone | Main session, delegating to `architect` | One ADR in `docs/adr/`, after you agree |
| `/tdd-cycle` | Behavior, or plan file and task | Anyone | Main session, one engineer writes | Code and tests on a task branch |
| `/fix-bug` | Bug report or issue | Anyone | Main session, one engineer writes | Code and tests on a task branch |
| `/refactor-code` | Target and problem | Anyone | Main session, one engineer writes | Code on a task branch |
| `/security-audit` | `[path]`, default the repository | Anyone | `security-engineer`, forked, read-only | Nothing |
| `/write-docs` | Package, feature, or document | Anyone | Main session, owner by document type | Documentation |
| `/prepare-release` | `<version> [target] [previous-tag]` | **Human only** | Main session with `qa-engineer` and `security-engineer` | Changelog on a task branch, if you ask |

"Human only" skills set `disable-model-invocation: true`: Claude cannot start them on its own. They act on a human approval, so a human starts them.

"Forked" skills set `context: fork`. They run as the named agent in a fresh context that has not seen the conversation, with Edit and Write disallowed, so the reviewer judges the repository and not the author's account of it.

`/cf-security-review` is deliberately not named `security-review`. A project skill with that name would replace Claude Code's built-in `/security-review`, which stays available and can be run as well.

How the workflow skills chain together is in [workflows.md](workflows.md).

## Using skills

**Invoke one directly.** Type the command and its arguments:

```text
/plan-feature Add structured request logging with a request ID
/verify-change docs/plans/request-logging.md
/security-audit internal/auth
```

**Let Claude load one.** Describe the task. Claude loads the Go skills whose descriptions match, for example `go-context-concurrency` when you ask for a worker pool. You can also name one: "follow `go-error-handling` here". Typing `/go-testing` loads that skill's text into the conversation.

**Through an agent.** Each agent preloads the skills in the table above when it starts, and its instructions list others to load when a task touches them. The read-only agents read other skill files directly.

## Writing or changing a skill

Changes under `.claude/` need human approval; the guard hook prompts for it.

1. **Check for overlap first.** Extend an existing skill before adding one. Two skills that cover the same ground give agents two answers.
2. **Layout.** `.claude/skills/<name>/SKILL.md`, plus supporting files in the same directory when a template is needed. Refer to them with `${CLAUDE_SKILL_DIR}`.
3. **Name.** Lowercase letters, digits, and hyphens; the same as the directory. Go engineering skills start with `go-`. Workflow skills are verb-first. Do not reuse the name of a Claude Code built-in.
4. **Front matter.** Simple `key: value` lines and `- item` lists.

   | Field | Used here for |
   |---|---|
   | `name`, `description` | Required. The description leads with what the skill covers and says when to use it; keep it short, because every description is always in context. |
   | `argument-hint` | Workflow skills: shown in the command menu. |
   | `disable-model-invocation: true` | Skills only a human may start. |
   | `context: fork`, `agent`, `background: false`, `disallowed-tools` | Independent, read-only reviews. |

   Do not use `allowed-tools`: it pre-approves tools without a prompt.
5. **Body.** Write it for a reader with no other context. State the rules, give a short correct example where one helps, and end with a checklist. Workflow skills use `$ARGUMENTS`, name the agent for each step, and state the validation and the approval gates.
6. **Register it.** Add the name to `scripts/check_framework.py` and a row to this document, and to [workflows.md](workflows.md) if it is a workflow skill.
7. **Check.** `./scripts/check-framework.sh` validates front matter, names, cross-references, and that this document lists every skill.
