---
name: prepare-release
description: Release preparation. Run the pre-release checks for a target commit and draft the changelog, release notes, and operational checklist, without tagging, publishing, or deploying. Run by a human.
argument-hint: "<version, e.g. v1.4.0> [target commit or branch] [previous tag]"
disable-model-invocation: true
---

# Prepare release

Arguments: $ARGUMENTS

Agents prepare release notes, checklists, and deployment instructions. They do not tag, publish, or deploy.

## 1. Scope

1. Confirm the proposed version, the target commit, and the previous release tag with the user. If the version or target was not given, ask. If there is no previous tag, say so and treat the whole history as the release scope.
2. Resolve the target to a full commit ID and record it. Everything below describes that commit.
3. List the changes in scope: `git log --oneline <previous-tag>..<target>` and the merged plans in `docs/plans/`.

## 2. Checks

The orchestrator coordinates; the qa-engineer agent runs verification and the security-engineer agent runs the security checks. Run each check on the target commit and record the command, the result, and the evidence. Follow `go-release-management`.

1. Working tree clean at the target commit.
2. `./scripts/verify.sh`.
3. `./scripts/check-framework.sh`.
4. With a `go.mod`: `go mod tidy` leaves no diff, `go mod verify` passes, no unexplained `replace` directives.
5. `govulncheck ./...`, or NOT RUN with the reason if it is not installed.
6. CI status on the exact target commit, if a connected tool can read it; otherwise ask the human to confirm it.
7. Open blocking findings from `/review-change`, `/cf-security-review`, or `/security-audit`.
8. Exported API changes since the previous tag, and whether the proposed version matches them. The architect agent proposes the version; a human decides it.
9. Migrations in scope: rollout order, rollback, and compatibility between the old and new versions running together.

A failed or unrun check is reported as such. Do not adjust code, tests, or checks to make a release pass; send failures back through `/fix-bug`.

## 3. Draft

1. Changelog: move "Unreleased" entries under the new version and date in `CHANGELOG.md`, on a task branch, if the user wants the file updated. Otherwise present the text.
2. Release notes for people upgrading: what changed, what they must do, what may break, migrations, configuration changes, deprecations. Derive every entry from the changes in scope and mark anything unverified.
3. Operational checklist for the human operator: environment, backups, migration steps, deployment steps under the organization's approved process, health checks, metrics to watch, rollback criteria and steps.

## 4. Stop

Present the check results, the drafts, and a clear recommendation: ready, or not ready and why. Then stop.

The following are human actions and are not performed by this skill:

- deciding the version and approving the release,
- creating and pushing the tag,
- publishing the release and its artifacts,
- merging into a protected or release branch,
- running migrations and deploying to any shared environment,
- verifying health checks, logs, and metrics, and recording the outcome.

Do not run `git tag`, `git push`, `gh release`, or any deployment or migration command unless the user explicitly requests that specific action at that moment. Production deployments and production migrations are never run by an agent.
