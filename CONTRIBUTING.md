# Contributing

How people and agents develop in this repository. The rules agents follow are in [AGENTS.md](AGENTS.md); this document is the practical procedure around them.

## Setup checklist

- [ ] Ubuntu updated; `git`, `python3`, and Go installed
- [ ] Git identity configured
- [ ] Claude Code installed from official Anthropic documentation, and authenticated
- [ ] Repository cloned
- [ ] `./scripts/check-framework.sh` passes
- [ ] [AGENTS.md](AGENTS.md) and [docs/engineering/security.md](docs/engineering/security.md) read
- [ ] No production credentials in the shell environment or local files
- [ ] GitHub access is least-privilege
- [ ] MCP servers reviewed individually before enabling
- [ ] First run completed in read-only mode
- [ ] First implementation tested on a disposable branch
- [ ] Human merge and deployment gates verified

## Daily cycle

1. Update your local `main` with `git pull --ff-only`.
2. Create a task branch or worktree.
3. Start Claude Code in the repository root.
4. Review the plan before implementation.
5. Monitor agent tasks and inspect generated diffs.
6. Run verification and independent reviews.
7. Prepare the pull request; a human reviews and merges.
8. A human deploys and verifies.

## Choosing how to work

Pick the workflow that matches the request. Each is described, with its agents, validation, and approval gates, in [docs/engineering/workflows.md](docs/engineering/workflows.md).

| You want to | Run |
|---|---|
| Add or change behavior | `/plan-feature`, approve the plan, then `/implement-feature` |
| Decide something that will last | `/design-architecture` |
| Implement a small defined behavior | `/tdd-cycle` |
| Fix a defect | `/fix-bug` |
| Restructure without changing behavior | `/refactor-code` |
| Write or fix documentation | `/write-docs` |
| Get a version ready | `/prepare-release` |

Small, obvious changes do not need a plan. Anything that changes a public API, a data model, a dependency, or the engineering system does.

## Branches and commits

The full policy is [docs/engineering/policies/git-policy.md](docs/engineering/policies/git-policy.md).

- Work on a task branch: `feat/...`, `fix/...`, `refactor/...`, `docs/...`. Never on `main`, `master`, or `release/*`.
- Keep commits focused. The message says why, not just what.
- Inspect `git status`, `git diff`, and the staged diff before committing.
- No force pushes. No `git reset --hard` or `git clean -f`. No `--no-verify`. Recover with a new commit or a new branch.
- Never commit secrets, local databases, build output, or customer data.

## Writing Go

The Go module exists. `go.mod` and its first package, `internal/buildinfo`, were created as [ADR 0001](docs/adr/0001-module-initialisation.md) specifies. A new package needs an approved plan, and each further area of the platform or binary under `cmd/` is a separately approved phase. A new dependency, or any other change to `go.mod`, needs human approval at the moment of the change.

When you write Go:

- Follow `.claude/rules/` and the `go-*` skills; start with `go-idioms`. The index is [docs/engineering/skills.md](docs/engineering/skills.md).
- Record design decisions that will last as ADRs in `docs/adr/`.
- Standard library first. A new dependency needs approval before `go get`; `go-dependency-management` lists what to justify.
- Write the test with the code, and a regression test with every bug fix.
- Document every exported identifier.

## Verifying a change

```bash
./scripts/verify.sh            # gofmt -l, go vet, go build, go test -race, go mod checks
./scripts/check-framework.sh   # when .claude/, .github/, scripts/, or docs/engineering/ changed
```

`verify.sh` changes no files and reports each check as PASS, FAIL, or SKIP. It is the same script `/verify-change` and CI run. Report the exact commands you ran and what they printed. Label anything unrun, blocked, flaky, or skipped.

Before asking a human to review, run the three independent checks, passing the plan file if there is one:

```text
/verify-change docs/plans/<name>.md
/cf-security-review docs/plans/<name>.md
/review-change docs/plans/<name>.md
```

## Pull requests

1. Run `/prepare-pr` to draft the title and body from [.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md). It does not push or open anything.
2. Push the branch and open the pull request yourself, or ask Claude to do that specific action.
3. CI must pass.
4. A human reviews the diff and approves the merge. An agent's APPROVE recommendation is input to that decision, not a substitute for it.
5. Deployment is approved separately, by a human, after merge.

## Parallel work

Use a separate Git worktree for each concurrent writer, under `worktrees/` (ignored by Git). One writer per worktree, one owner per file or package. Agree API contracts before two engineers work in parallel.

Keep concurrency modest: two to four coding workers at first. Increase only after measuring task success, review burden, context cost, and conflict rate.

## Recovery

- If an agent fails, inspect its worktree and `git status` before retrying.
- If tests fail, preserve logs and reproduce the failure.
- If a worktree is no longer needed, inspect its branch and uncommitted changes before removing it.
- Never use `git clean -fd`, `git reset --hard`, or destructive cleanup as a generic recovery step.
- If the guard hook blocks something you believe is legitimate, do not rephrase the command to get past it. Read the reason, and raise it with a maintainer.

## Changing the engineering system

`AGENTS.md`, `CLAUDE.md`, `.claude/`, `.github/`, `scripts/`, and `docs/engineering/` decide how every agent behaves and what it is allowed to do.

- Propose the change and get explicit human approval first. The guard hook prompts on edits to these paths for that reason.
- Keep it in its own pull request, separate from product changes.
- Change the instruction, the enforcement, the tests, and the documentation together. For a guard rule that means `.claude/hooks/guard.py`, `scripts/test_hooks.py`, and `docs/engineering/security.md`.
- A new skill or agent change is registered in `scripts/check_framework.py` and documented in `docs/engineering/`.
- Run `./scripts/check-framework.sh`.
- Do not loosen a deny rule, remove a hook, or give a read-only agent write tools to make a task easier.

How to write a skill: [docs/engineering/skills.md](docs/engineering/skills.md). How to change an agent: [docs/engineering/agents.md](docs/engineering/agents.md).

## Security

Do not open a public issue for a suspected vulnerability. See [docs/engineering/security.md](docs/engineering/security.md).

Never paste credentials, private keys, or customer data into a prompt, an issue, a commit, or a test fixture.
