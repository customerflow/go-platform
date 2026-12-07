# Agent permission policy

## Baseline

- Use Claude Code's normal permission prompts; do not use bypass-permissions mode. The shared settings disable it.
- Keep `.claude/settings.local.json` untracked and review local overrides. Do not use it to weaken deny rules or remove the guard hook.
- Deny reading common secret paths, but remember this is not a complete sandbox.
- Grant the minimum tools needed to each agent. Every agent definition has an explicit `tools` list; none inherits every tool.
- QA, Code Reviewer, and Security Engineer are read-only. Their agent definitions list only `Read, Grep, Glob, Bash`, so they have no Edit, Write, or Agent tool. Bash can still write files, so this is a guardrail, not a sandbox.
- The Product Manager has no shell.
- `/review-change`, `/cf-security-review`, and `/security-audit` run as those agents in a forked context that has not seen the implementation conversation.
- Skills do not use `allowed-tools`, which would pre-approve tools without a prompt.
- Use MCP servers only after reviewing their tools, scopes, and data handling. `.mcp.json` is a sensitive file; changing it needs approval.
- Do not connect production systems.

## Pre-approved commands

The shared settings allow, without a prompt, Go verification commands (`go build`, `go test`, `go vet`, `go list`, `go doc`, `gofmt`, read-only `go mod` subcommands) and this repository's check scripts. These run code from the repository. Nothing that publishes, deploys, installs, or deletes is pre-approved.

## Approval required

Explicit human approval is required for:
- Merge, release, or deployment.
- Pushes to protected branches.
- Destructive database/schema/data operations.
- Authentication/authorization policy changes.
- Credential or permission changes.
- Creating or changing `go.mod`, and new dependencies.
- Changes to `.claude/`, `.github/`, `AGENTS.md`, `CLAUDE.md`, and deployment or infrastructure configuration.
- New paid services, dependencies with material licensing impact, or telemetry.
- External messages, purchases, or customer-facing actions.

The full list and how each item is enforced: `AGENTS.md` and [../security.md](../security.md).

## Worktree policy

- One writer per worktree.
- One owner per file/module at a time.
- No shared mutable worktree among parallel agents.
- Inspect status and diff before integrating.
