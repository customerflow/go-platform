---
name: go-release-management
description: Go release management - semantic version tags, changelog and release notes, pre-release checks, reproducible builds with version stamping, retracting bad versions. Use when preparing or reviewing a release of this module or its binaries.
---

# Release management

How a Go module and its binaries are versioned and released. The `/prepare-release` workflow runs the checks and drafts the notes; this skill is the reference.

## Human-controlled

Agents prepare; humans release. Explicit human approval at the moment of action is required to:

- create or push a version tag,
- publish a release or its artifacts,
- merge into a protected or release branch,
- deploy to any shared environment, and
- run a migration against any shared database.

Agents never deploy to production or run production migrations.

## Versions

- Tags are `vMAJOR.MINOR.PATCH`, on the commit being released. Pre-releases are `v1.4.0-rc.1`.
- **PATCH**: backward-compatible fixes. **MINOR**: backward-compatible additions. **MAJOR**: anything that breaks exported API, wire format, configuration, or documented behaviour.
- `v0.y.z` carries no compatibility promise; say so in the README while it applies.
- From `v2`, the module path ends in `/v2` and every import changes (see `go-module-design`).
- **A published tag is permanent.** The module proxy and checksum database remember it. Never move, delete, or re-push a tag. Fix forward with a new version, and add a `retract` directive naming the bad one with a reason.

## Changelog and release notes

`CHANGELOG.md` records user-visible changes under an "Unreleased" heading as they merge, grouped as Added, Changed, Deprecated, Removed, Fixed, Security. A release moves that section under the new version and date.

Release notes are written for the people upgrading: what changed for them, what they must do, what might break. List migrations, configuration changes, and deprecations explicitly. Derive notes from merged changes; do not invent entries, and mark anything unverified.

## Pre-release checks

Every item is run, not assumed, with its command and result recorded.

```bash
git status --short                 # clean tree at the intended commit
./scripts/verify.sh                # gofmt, vet, build, test -race
go mod tidy && git diff --exit-code go.mod go.sum   # tidy leaves no diff
go mod verify
govulncheck ./...
grep -n '^replace' go.mod          # expect none, or a recorded reason
```

Also confirm:

- CI is green on the exact commit.
- No unresolved blocking review or security findings.
- Exported API changes match the version bump. `gorelease` (`golang.org/x/exp/cmd/gorelease`) compares against the previous tag and suggests the correct bump; installing it needs approval.
- Migrations have a rollout and rollback plan, and backups are confirmed by a human.
- The changelog covers every user-visible change since the last tag.

## Building binaries

Builds should be reproducible and say what they are.

```bash
CGO_ENABLED=0 go build -trimpath \
  -ldflags "-s -w -X main.version=$(git describe --tags --always --dirty)" \
  -o bin/<binary> ./cmd/<binary>
```

- `-trimpath` removes local paths from the binary.
- Stamp the version with `-X`, or read it at run time from `debug.ReadBuildInfo`, which already carries the VCS revision and dirty flag.
- Build releases from a clean checkout of the tag, in CI, never from a developer or agent working tree.
- Never embed secrets through `-ldflags` or build arguments.

## Roles

| Step | Who |
|---|---|
| Scope and target commit | Human, with the orchestrator |
| Checks, changelog, draft notes | Orchestrator with qa-engineer and security-engineer |
| Version number | Proposed by the architect from the API diff; decided by a human |
| Tag, publish, deploy, verify | Human |

## Checklist

- [ ] Scope and target commit confirmed by a human.
- [ ] Every pre-release check run, with command and result recorded.
- [ ] Version bump matches the nature of the changes.
- [ ] Changelog and release notes complete and accurate.
- [ ] Rollout, rollback, and migration steps written down.
- [ ] Nothing was tagged, pushed, published, or deployed by an agent without explicit approval.

## Related skills

`go-module-design`, `go-dependency-management`, `go-documentation`, `go-security`.
