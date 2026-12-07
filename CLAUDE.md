# CustomerFlow Go Platform

The operating instructions for this repository are in `AGENTS.md`, imported here so that Claude Code and other agent tools read the same text. Do not duplicate them in this file.

@AGENTS.md

## Claude Code in this repository

- **Agents**: `.claude/agents/`. Eight specialists. Delegate with the Agent tool by name.
- **Skills**: `.claude/skills/`. Eighteen `go-*` skills hold Go engineering guidance and load when a task matches. Thirteen workflow skills are the slash commands (`/plan-feature`, `/implement-feature`, `/verify-change`, `/review-change`, `/cf-security-review`, `/prepare-pr`, `/design-architecture`, `/tdd-cycle`, `/fix-bug`, `/refactor-code`, `/security-audit`, `/write-docs`, `/prepare-release`).
- **Commands**: there is no `.claude/commands/` directory. Claude Code treats skills as commands, and a command file with the same name as a skill would be shadowed by it.
- **Rules**: `.claude/rules/` loads into every session.
- **Hooks and permissions**: `.claude/settings.json` runs `.claude/hooks/guard.py` before every Bash, Edit, and Write call. A `deny` from the guard is final for the session. An `ask` means the human decides at the prompt.
- **`/implement-feature`, `/prepare-pr`, `/prepare-release`** are started only by a human. Do not try to run their steps on your own initiative.
- **`/review-change`, `/cf-security-review`, `/security-audit`** run as read-only agents in a forked context that has not seen the conversation.
- `/cf-security-review` is this repository's review. Claude Code's built-in `/security-review` stays available and can be run as well.

## Commands

```bash
./scripts/verify.sh            # gofmt, go vet, go build, go test -race (skipped until go.mod exists)
./scripts/check-framework.sh   # validates .claude/, the guard hook, and the engineering documents
python3 scripts/test_hooks.py  # the guard hook's own tests
```

## Local overrides

Personal settings go in `.claude/settings.local.json`, which is not committed. Do not use it to weaken the deny rules or remove the guard hook.
