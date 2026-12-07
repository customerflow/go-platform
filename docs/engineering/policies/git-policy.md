# Git policy

- Never work directly on `main`, `master`, or a protected branch (`release/*`).
- Use descriptive task branches such as `feat/conversation-assignment`, `fix/token-expiry`, `refactor/billing-boundaries`, `docs/package-overview`.
- Keep commits focused and explain why, not just what.
- Do not amend or rewrite shared history without approval.
- Do not force-push.
- Do not use `git reset --hard`, `git clean -f`, or other destructive commands. Recover with a new commit (`git revert`) or by starting a new branch from the last good commit.
- Do not bypass hooks or checks with `--no-verify`.
- Never commit secrets, local databases, build outputs, or customer data.
- Inspect `git status`, `git diff`, and staged diff before commit.
- Merges need explicit human approval. Update a task branch with `git pull --ff-only` or `git fetch`; ask before merging or rebasing.
- Push a branch or open a pull request only when the human asked for that action.
- Tags are created and pushed by a human. A published tag is never moved or deleted.
- Use a separate worktree for each concurrent writer, under `worktrees/`, which is ignored.
- Human owns merge approval and protected-branch policy.

The guard hook enforces the recognizable parts of this policy; see [../security.md](../security.md).
