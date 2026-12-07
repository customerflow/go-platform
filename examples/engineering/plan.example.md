# Implementation plan: Build information (example)

> Illustration only. This plan has not been proposed or approved and must not be implemented. It shows the level of detail `/plan-feature` produces from [feature-request.example.md](feature-request.example.md). Package names and paths in it are hypothetical.

## Status

Draft

<!-- One of: Draft, Approved, In progress, Complete.
     /plan-feature always writes Draft. Only a human approval changes it to Approved. -->

## Base branch

main

## Problem and outcome

Operators cannot tell which version and commit a running binary was built from. After this change, every binary built from the platform can report its version, commit, dirty flag, and Go version, through one small package and a `--version` flag.

## Acceptance criteria

1. A binary built from a tagged commit in a clean tree reports that tag as its version.
2. A binary built from an untagged commit reports a version that identifies the commit.
3. A binary built from a tree with uncommitted changes reports that the tree was dirty.
4. A binary built without version control information reports the version as unknown and does not fail.
5. The package documentation includes a runnable example that passes under `go test`.

## Existing behavior and affected packages

Verified by reading the repository: there is no build-information code and no binary yet. Nothing existing changes behavior.

Assumption: the module exists and at least one binary under `cmd/` exists by the time this is implemented.

## Proposed design

One new internal package with a pure core and a thin edge:

- A pure function turns the build settings (a slice of key/value pairs) into an `Info` value. It has no I/O and is table-tested with every case in the acceptance criteria.
- A thin function reads the settings the Go toolchain embeds in the binary (`runtime/debug.ReadBuildInfo`) and passes them to the pure function.
- `Info` is a small value type with a `String` method. Its zero value means "unknown".

No ADR is needed: this adds one internal package inside existing boundaries and introduces no dependency.

Alternative considered: stamping the version with `-ldflags -X` at build time. Not chosen, because it needs every build command to pass the flag, and the toolchain already records the same information.

## Package and module impact

- New package: `internal/buildinfo` (hypothetical path). Not exported outside the module.
- No change to `go.mod`. No new dependency. Standard library only.

## Data model and migration

None.

## API/events/contracts

Internal Go API only:

- `Info` with fields for version, revision, dirty flag, build time, and Go version.
- A function returning the running binary's `Info`.
- `Info.String()` for the `--version` output. The output format is documented and covered by a test, because scripts may parse it.

## Consumer-facing surface

- The `--version` flag convention for binaries, documented in the package comment.
- A runnable `Example` in `example_test.go`.
- A paragraph in `README.md` on how to find a binary's version.

## Security and privacy

Build information is not secret, but it tells an attacker which version is running. This change prints it only on an explicit local `--version`. Exposing it over the network is out of scope and would need its own review. No input from outside the process is parsed.

## Tasks and ownership

| Task | Owner | Packages/files | Dependencies | Acceptance check |
|---|---|---|---|---|
| 1. Pure parsing function and `Info`, test-first | backend-engineer | `internal/buildinfo/` | none | Criteria 1 to 4 as table tests |
| 2. Reader for embedded build settings | backend-engineer | `internal/buildinfo/` | 1 | Returns unknown, without error, when settings are absent |
| 3. `--version` output, example, package documentation | frontend-engineer | `internal/buildinfo/example_test.go`, `README.md` | 1 | Criterion 5; output format test |

Tasks 1 and 2 share a package and one owner, so they run in sequence. Task 3 starts when task 1 has fixed the `Info` type.

## Test plan

```bash
go test -race -count=1 ./internal/buildinfo/...
go test -run Example ./internal/buildinfo/...
./scripts/verify.sh
```

Table tests cover: tagged clean build, untagged build, dirty tree, missing settings, and malformed settings.

## Rollout and rollback

No deployment step. The package is inert until a binary calls it. Rollback is reverting the commit.

## Risks and open questions

- Open: module version format or Git describe format for the version string? Blocks task 3, not tasks 1 and 2.
- Risk: build information is absent under `go run` and in tests. Covered by criterion 4.

## Additional approvals required

None. No dependency, no `go.mod` change, no exported API outside `internal/`, no CI or agent-configuration change.

## Human approvals

<!-- /implement-feature runs only when "Plan approved" is ticked with a name and date. -->

- [ ] Plan approved (by, date):
- [ ] Merge approved (by, date):
- [ ] Deployment approved (by, date):
