# Security, approvals, and threat model

What this engineering system protects, which human approvals it requires, and exactly how far each one is technically enforced.

## Assets to protect

Source code, intellectual property, API credentials, SSH keys, customer data, local databases, GitHub permissions, and deployment environments.

## Threats

- Prompt injection in repository files, issues, docs, or tool output.
- Accidental secret disclosure in prompts or logs.
- Destructive shell commands or migrations.
- Excessive MCP/GitHub permissions.
- Malicious dependencies or install scripts.
- Cross-tenant data exposure in SaaS projects.
- Unreviewed code reaching protected branches or production.
- An agent weakening its own guardrails to finish a task.

## Controls

- Human approval for merge and deployment.
- No production credentials or customer data in the agent environment.
- Least-privilege GitHub tokens and MCP scopes.
- Normal Claude Code permission prompts; no unrestricted mode.
- A guard hook that denies or requires approval for recognizable risky actions.
- Explicit, minimal tool lists per agent; three review agents are read-only.
- Secret scanning and `.gitignore`.
- Isolated test databases and disposable environments.
- Worktrees for parallel writers.
- CI checks and independent review.
- Inspect external scripts and dependencies before execution.

## Three kinds of enforcement

| Kind | What it is | What it stops |
|---|---|---|
| **Instruction** | `AGENTS.md`, rules, agent and skill text | An agent that is following its instructions. Nothing else. |
| **Local guardrail** | The guard hook and the permission rules in `.claude/settings.json` | Recognizable commands and file paths, in sessions that load this repository's settings. |
| **Host control** | Branch protection, required reviews, and environments on GitHub | Everyone, including a human with a terminal. Not configured by this repository. |

Only a host control is a security boundary. The local guardrail reads the text of a command; it cannot see what a program does once it runs, and a session that does not load `.claude/settings.json` does not run it.

## Approval gates and how each is enforced

The gates are defined in `AGENTS.md`. "Ask" means Claude Code shows the human a permission prompt with the reason. In a non-interactive session, a prompt nobody can answer is a denial.

| Gate | Instruction | Local guardrail | Host control still needed |
|---|---|---|---|
| Git merges | Yes | **Ask** on `git merge`, `git pull` without `--ff-only`, `gh pr merge`, and state-changing `gh api` calls | Required reviews on protected branches |
| Protected branch modification | Yes | **Ask** on commit or push to `main`, `master`, `release/*`; **deny** on deleting one | Branch protection: no direct pushes, no force pushes, no deletion |
| Production deployment | Yes | **Deny** on deployment tooling whose command mentions production; **ask** on any other use of that tooling | Environments with required reviewers; no production credentials in agent sessions |
| Production database migration | Yes | **Deny** on database and migration tools whose command mentions production; **ask** on any other use | Database credentials not available to agent sessions |
| Destructive operations | Yes | **Deny** on `git reset --hard`, `git clean -f`, history rewriting, removal of the repository or home directory; **ask** on recursive deletion, discarding working-tree changes, destructive SQL | Backups; branch protection |
| Sensitive infrastructure changes | Yes | **Ask** on any edit or shell write to `.claude/`, `.github/`, `AGENTS.md`, `CLAUDE.md`, `.mcp.json`, Dockerfiles, and deployment or infrastructure directories | Code owners for those paths |
| Module and dependency changes | Yes | **Ask** on `go get`, `go install pkg@version`, `go mod init`, `go mod edit`, `go mod vendor`, edits to `go.mod`; **deny** on hand edits to `go.sum` and on weakening module verification | Dependency review in pull requests |
| Public contract and auth changes | Yes | None. These are not recognizable from a command. | Review |
| Releases | Yes | **Ask** on creating, deleting, or pushing tags and on `gh release`; **deny** on moving a tag | Tag protection |
| Pushing, opening pull requests | Yes | Ordinary push of a task branch falls to Claude Code's normal prompt | |
| Plan and ADR approval | Yes | **Ask** on any edit that records an approval in `docs/plans/` or `docs/adr/`; `/implement-feature` refuses an unapproved plan and cannot be started by the model | |

### Never performed by an agent

| Rule | Local guardrail |
|---|---|
| No force pushes | **Deny**: `--force`, `-f`, `--force-with-lease`, `--mirror`, `+refspec` |
| No destructive Git commands | **Deny**: `reset --hard`, `clean -f`, `filter-branch`, `filter-repo`, reflog deletion, `gc --prune`, `update-ref -d`, `tag -f` |
| No bypassing verification | **Deny**: `--no-verify`, starting Claude Code with permission checks skipped; bypass mode disabled in settings |
| No hardcoded secrets | **Deny** on writing content that matches a private key, cloud or platform token, or a URL with embedded credentials; **ask** on a literal assigned to a password- or key-like name; CI scans tracked files |
| No reading secret files | **Deny** on `Read` of `.env*`, `secrets/`, `.private/`, key and certificate files; **deny** on shell commands that read them, and on `git add` of them |
| No unvetted remote code | **Deny** on piping a download into a shell; **ask** on package installs and `go run pkg@version` |

The complete behavior is specified by `scripts/test_hooks.py`, which is the place to look for exactly what is and is not caught.

## Permission rules

`.claude/settings.json` sets, for every session in this repository:

- `defaultMode: "default"` and `disableBypassPermissionsMode: "disable"`.
- **deny**: reading secret files; force pushes; `git reset --hard`; `git clean -f`; `--no-verify` commits; `git filter-branch`; `go env -w`.
- **ask**: `git merge`, `git rebase`, `gh pr merge`, `gh release create`, `gh workflow run`, `go get`, `go mod init`, `kubectl`, `docker push`, `psql`.
- **allow**: a short list of Go verification commands that an autonomous workflow runs constantly (`go build`, `go test`, `go vet`, `go list`, `go doc`, `gofmt`, `go version`, `go env`, read-only `go mod` subcommands) and this repository's own check scripts.
- **hooks**: `run-guard.sh bash` before every Bash call and `run-guard.sh files` before every Edit, Write, and NotebookEdit call, each with `onFailure: "block"`.

Deny beats ask, and ask beats allow. The rules are a deliberately short repeat of the most important guard decisions, so that those hold even if the hook cannot run. The guard is the complete policy; the rules are the backstop.

The guard fails closed. A missing `python3`, a missing `guard.py`, or input it cannot parse blocks the tool call. `onFailure: "block"` covers the case where the hook command itself cannot start; Claude Code versions that predate that field ignore it, and there a hook that cannot start does not block.

The allowlist is a deliberate trade. `go test` and `go build` run code from the repository, including code an agent just wrote, so allowing them without a prompt is what makes development autonomous and also why the environment matters: see Limitations. Everything else falls to Claude Code's normal prompt. Add personal conveniences in `.claude/settings.local.json`, never by loosening the shared file.

## What a repository administrator must configure

These cannot be set from inside the repository. Until they are, the merge and protected-branch gates rest on instructions and the local guardrail only.

1. **Branch protection or a ruleset** on `main` and `release/*`: require a pull request, at least one human approval, passing status checks (`Framework`, `Go`), and block force pushes and deletion.
2. **Code owners** for `.claude/`, `.github/`, `AGENTS.md`, `CLAUDE.md`, and `scripts/`, with "require review from code owners" on.
3. **Environments with required reviewers** for any deployment workflow, and no deployment credentials outside them.
4. **Secret scanning and push protection.**
5. **Tag protection** for `v*`.
6. **Least-privilege tokens** for agent sessions: no administration rights, no access to production.

## Limitations

Claude instructions and deny rules are not a security sandbox. For untrusted code, use a disposable VM/container, restricted OS user, network restrictions, and no personal credentials. Review Anthropic's current security and permission documentation before changing settings.

Specifically:

- The guard matches command text. A script, a Makefile target, a test, or a program can do anything its author wrote; the guard sees only the command that starts it.
- The read-only agents have Bash, and Bash can write files.
- Secret detection is pattern matching. It misses secrets in unfamiliar formats and can flag harmless strings.
- "Production" is recognized by the word in the command. A production target reached through an innocuous-looking alias or environment variable is not recognized, which is why production credentials must not be present at all.
- A session started outside this repository, or with different settings, does not run the guard.

## Changing this policy

The policy is implemented in `.claude/hooks/guard.py` and `.claude/settings.json`, specified by `scripts/test_hooks.py`, and described here and in `AGENTS.md`. Change all of them together, in one pull request that a human approves, and run `./scripts/check-framework.sh`. Add a test for every rule you add or relax. An agent that finds the guard in its way stops and asks; it does not edit the guard.

## Reporting a vulnerability

Do not open a public issue for a suspected vulnerability, and do not put exploit detail in a commit message or pull request. Report it privately to the repository maintainers. A dedicated security contact has not been published for this repository yet; publishing one is listed as an open item in `README.md`.
