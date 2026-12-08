# ADR 0001: Module initialisation: module path, Go version, and initial layout

## Status

Accepted

## Date

2026-12-07

## Context

The repository holds only the engineering foundation. There is no `go.mod` and no `.go` file (verified: `git ls-files`, directory listing). `docs/adr/` holds only `README.md`. README "Open items" lists "Module path and Go version, decided in the module-initialisation phase".

Forces:

- The repository is `github.com/customerflow/go-platform`, public. `LICENSE` reserves all rights and is an open item.
- CI installs Go with `actions/setup-go` using `go-version-file: go.mod`, then runs `./scripts/verify.sh` (verified in `.github/workflows/ci.yml`). Whatever `go.mod` says is what CI builds with.
- `scripts/verify.sh` skips `go vet`, `go build` and `go test -race` when `go list ./...` is empty. `go vet` and `go test` exit 1 on a package-less module (verified in a scratch module on go1.24.7).
- The local toolchain is go1.24.7, built 2025-08-27, with `GOTOOLCHAIN=auto` (verified). A `go` line above 1.24.7 makes every `go` command in the checkout download the named toolchain through `proxy.golang.org`.
- Go 1.27.4 is the newest stable release and 1.26.11 the newest 1.26 patch (verified 2026-12-07 from the `golang.org/toolchain` version list on proxy.golang.org; go.dev itself is not reachable from the agent environment). Upstream supports the two newest minors, so 1.24 is out of support.
- The latest `staticcheck` and `govulncheck` both declare `go 1.26.0` (verified from their `go.mod` on proxy.golang.org). So 1.26.0 is the lowest toolchain that can run the verification tools.
- Later phases add database, authentication, HTTP and Redis areas. This ADR must not constrain them.

## Decision

1. **Module path.** The module path is `github.com/customerflow/go-platform`.
2. **One product module.** The root module is the only module that holds product code. It has no package at the module root and no package outside `internal/`. It is `v0`, and Phase 2 creates no tag.
3. **`go.mod` content.** The file is exactly:

   ```text
   module github.com/customerflow/go-platform

   go 1.27.0

   toolchain go1.27.4
   ```

   The `toolchain` line names the latest 1.27 patch release on the day of implementation, confirmed by a human. It is 1.27.4 as of 2026-12-07. If the newest stable minor is no longer 1.27 by then, the rule in item 4 applies with that minor; the floor is 1.26.0.
4. **Version policy.**
   - The `toolchain` line names the exact release CI builds with. It is always the latest patch of an upstream-supported minor.
   - A Go patch release is adopted promptly in a one-line pull request that changes only `toolchain`.
   - A new minor is adopted after its first patch release and before the current minor leaves support: first `toolchain`, then, in a separate pull request, the `go` line.
   - The `go` line is `1.M.0`. Raising it changes language semantics and GODEBUG defaults, so its pull request cites the release notes it was checked against.
   - The `go` line is never raised as a side effect of `go get` without being called out.
   - Every change to either line needs human approval. This ADR is the standing policy; a bump does not need a new ADR.
   - `GOTOOLCHAIN` stays at its default. Nobody runs `go env -w`.
5. **Day-one layout.** Phase 2 creates `go.mod` and `internal/buildinfo/` and nothing else at the top level.
6. **First package.** `internal/buildinfo` reports the version, VCS revision and Go version of the running binary. It reads `runtime/debug.ReadBuildInfo` at the edge and maps it with a pure, table-tested function. It uses the standard library only and has no package-level state. A sketch of the surface, for the plan to settle: `type Info struct{...}` and `func Read() Info`.
7. **Deliberately not created.** `cmd/`, `pkg/`, `api/`, `internal/platform/`, `migrations/`, `vendor/`, `go.work`, a Makefile, a Dockerfile, a root package, and any database, authentication, HTTP or Redis package.
   - `cmd/<binary>/` arrives with the first binary that has an approved name and purpose.
8. **Invariant.** The root `go.mod` has no `require` block and the root has no `go.sum` until an accepted ADR adds the first product dependency.

## Alternatives considered

- **Vanity module path** (`go.customerflow.com/platform`). It would decouple the path from the Git host. It needs a controlled domain and a server for go-import metadata, and neither is verified to exist. The path can still be changed cheaply before the first tag and the first external importer.
- **Non-resolvable path** (`platform`). It breaks `go install` and the rule in `go-module-design` that the module path is the repository URL.
- **`go 1.26.0` with `toolchain go1.27.4`.** This is the literal reading of "the `go` directive is the minimum". Not chosen: nothing outside can import this module, so the minimum has no audience; CI would not test the 1.26 floor; and the module would run with 1.26 GODEBUG defaults.
- **Single line `go 1.27.4`, no `toolchain`.** The `go` line is a hard minimum in every `GOTOOLCHAIN` mode and under any `setup-go` behaviour. Not chosen as the default because a patch bump and a language-version change would then look the same in a diff. It is the pre-agreed fallback if the first CI run does not install the `toolchain` version.
- **`go 1.24.x`, matching the local toolchain.** 1.24 is out of upstream support and cannot build the current tools.
- **Package-less module.** Smallest diff, but vet, build and race tests stay skipped, and the first feature pull request would debug the pipeline and the feature together.
- **A placeholder `cmd/` binary.** No binary has an approved name or purpose.
- **A root `doc.go` package.** It would be a public package with no behaviour to test.
- **Multi-module or `go.work` from day one.** Nothing needs independent versioning.

## Consequences

### Package and module structure

- One module, one package, no import edges. Dependency direction is trivially inward.
- Later areas become `internal/<capability>/` with adapter sub-packages, each through its own ADR. Their drivers and clients become the first root `go.sum` entries.
- If a later phase needs an importable client or SDK, a new ADR decides between a public package and a separate module. Nothing here prevents either.

### Public API and compatibility

- There is no exported API outside `internal/` and no wire format. `v0` promises nothing.
- Because nothing is importable, the `go` line constrains no consumer.
- Changing the module path later costs one line plus an import rewrite, until the first tag or external importer.

### Security and privacy

- The Go toolchain becomes the largest dependency. It is pinned to an exact release, and each change is approval-gated.
- A toolchain auto-download is an implicit download and execution of a binary, verified against `sum.golang.org`. It can be triggered by allow-listed commands such as `go build` and `./scripts/verify.sh`.
- Under `GOTOOLCHAIN=local` the `toolchain` line is advisory. A stale local toolchain of the same minor builds silently; CI is the gate of record.
- Public path and licence (recalled from proxy.golang.org and pkg.go.dev documentation, not verified):
  - Anyone can request the module through proxy.golang.org once `go.mod` is on a public commit.
  - The checksum database then records the version hash permanently.
  - Without a redistributable licence the proxy keeps only a temporary copy, and pkg.go.dev does not render documentation.
  - None of this exposes more than the public repository already does. The path grants no licence.
  - `internal/` prevents import by other modules while the licence is unsettled.
  - If the repository goes private, the path still works with `GOPRIVATE` configured by a human.
- No secrets, no PII, no authentication behaviour.

### Performance and operations

- No runtime effect.
- CI installs one pinned toolchain.
- In agent sessions the first `go` command downloads the toolchain once, unless the image is updated.
- With no `go.sum`, the `setup-go` cache step is expected to warn rather than fail (assumption).

### Testing

- `verify.sh` stops skipping: `gofmt`, `go mod verify`, `go mod tidy -diff`, `go vet`, `go build` and `go test -race -count=1` all run on real code.
- `internal/buildinfo` has table-driven tests of the pure mapping function, with no clock and no network.
- `./scripts/check-framework.sh` must still pass.

## Migration, rollout and rollback

1. A human confirms the newest stable Go release and patch on go.dev/dl.
2. A human decides how agent and developer environments get that toolchain: update the image (recommended) or allow the auto-download.
3. On a task branch, create `go.mod`, add `internal/buildinfo` with tests, and update `README.md`, `CONTRIBUTING.md` and `docs/adr/README.md`.
4. Run `./scripts/verify.sh` and `./scripts/check-framework.sh`; report the output.
5. In the first CI run, check that the `----  toolchain:` line equals the `toolchain` directive. If not, switch to the single-line form.
6. No data migration, no deployment, no tag.

Rollback is a revert commit. Nothing is published by this phase. A checksum-database record created by a third-party request is permanent but contains only a hash.

## Approvals required

- Acceptance of this ADR, recorded by a human.
- Creating `go.mod`: module path, `go` line and `toolchain` line (AGENTS.md gate 7; `go-module-design` gate).
- Installing or auto-downloading the Go toolchain in agent and developer environments (gate 7, "installing tools").
- Later: every change to the `toolchain` line or the `go` line.
- Edits to `AGENTS.md` and `CLAUDE.md` to remove "there is no go.mod" (gate 6).
- Pushing the branch and opening the pull request (gate 10); merging (gate 1).
- Not required: no dependency, no public API, no authentication change, no migration.

## Assumptions still to confirm

- `actions/setup-go` v7.1.0 installs the `toolchain` version when one is present, and only warns when `go.sum` is missing.
- `go mod init` on Go 1.26 or later may write a `go` line one minor below the toolchain, so the lines are set explicitly.
- The toolchain download works through the agent environment's proxy; only module metadata was tested.

## Decision record

- [x] Accepted (by, date): Product Owner, 2026-12-07

## Related

- ADR 0002 (verification tool pinning) depends on this ADR.
- README "Open items": this ADR closes "Module path and Go version". The licence item stays open; settle it before the first tag.
