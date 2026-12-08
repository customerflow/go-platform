# ADR 0002: Pin verification tools in a separate tools module

## Status

Accepted

## Date

2026-12-07

## Context

`scripts/verify.sh` runs `staticcheck` and `govulncheck` only if they are on `PATH`, and neither is installed in the agent environment (verified). The check is skipped locally, and CI and local runs can differ. A comment in `.github/workflows/ci.yml` says to "pin them with go.mod tool directives in the module phase rather than installing @latest here". `go-module-design` and `go-dependency-management` say tools are tracked with `tool` directives and run through `go tool`.

Verified facts:

- Latest versions on proxy.golang.org: `honnef.co/go/tools` v0.8.2 (tag 2026.2.2, 2026-10-12) and `golang.org/x/vuln` v1.10.0 (2026-11-17). Both declare `go 1.26.0`. The zip hashes of both match `sum.golang.org`.
- staticcheck v0.8.2 requires `golang.org/x/tools` v0.51.0, `x/mod` v0.41.0, `x/sync` v0.23.0, `x/exp` and `x/exp/typeparams` at pseudo-versions, `github.com/BurntSushi/toml` at a pseudo-version, and `google/go-cmp`.
- govulncheck v1.10.0 requires `x/tools` v0.53.0, `x/mod` v0.43.0, `x/sync` v0.25.0, `x/sys` v0.50.0, `golang.org/x/telemetry` at a pseudo-version, and test-only modules.
- Licences, read from the module zips: `honnef.co/go/tools` is MIT; `golang.org/x/vuln` is BSD-3-Clause with the Go patent grant; the dependencies checked are BSD-3-Clause or MIT.
- Scratch experiments on go1.24.7, local fake tool, no downloads:
  - `go tool -modfile=tools/go.mod <tool> ./...` run from the root works. The tool runs in the root directory, its exit status propagates, and it writes no file in the checkout.
  - The root `go.mod` is unchanged and no root `go.sum` appears. Root `go list ./...` excludes `tools/`.
  - `go -C tools mod tidy -diff` and `go -C tools mod verify` work. Tool requirements appear as `// indirect`.
  - With `-modfile=tools/go.mod` the checksum file used is `tools/go.sum` (Go source, `modload/init.go`).
  - Under `GOTOOLCHAIN=local`, `go tool -modfile` enforces the `go` line of `tools/go.mod` and not the root's. By source reading, under `GOTOOLCHAIN=auto` the initial toolchain switch reads the `go.mod` in the working directory, which is the root. If the two files disagree, a run can download a second toolchain.
- `vuln.go.dev` is refused by the egress proxy in the agent environment (403). `proxy.golang.org` and `sum.golang.org` answer 200.
- The guard hook does not recognise several commands this design relies on being gated (exercised through `run-guard.sh`); see "Security and privacy".

Forces: "standard library first, every dependency needs human approval"; the ADR 0001 invariant that the root has no requirements; supply-chain review must be able to tell tool code from shipped code.

## Decision

1. **A nested tools module.** `tools/go.mod` declares `module github.com/customerflow/go-platform/tools`. It contains no Go files, is never tagged, and is never imported. It is a lock file for development tools.
2. **Tools.** It holds `tool` directives for `honnef.co/go/tools/cmd/staticcheck` at v0.8.2 and `golang.org/x/vuln/cmd/govulncheck` at v1.10.0. `tools/go.sum` is committed. `tools/` holds exactly those two files, `tools/go.mod` has no `replace` directive, and the two `tool` paths above are the only ones.
3. **Same Go lines.** `tools/go.mod` carries the same `go` and `toolchain` lines as the root `go.mod`. They change in the same pull request.
4. **Invocation.** Tools run from the repository root by full import path: `go tool -modfile=tools/go.mod honnef.co/go/tools/cmd/staticcheck ./...` and `go tool -modfile=tools/go.mod golang.org/x/vuln/cmd/govulncheck ./...`.
5. **`verify.sh` fails closed.** The two `command -v` blocks are replaced by checks that meet all of the following.
   - A root `go.mod` without `tools/go.mod` is a FAIL.
   - Three integrity checks run first: the `go` and `toolchain` lines of the two files are equal and the `go` line is not empty, compared as captured strings; `go -C tools mod verify`; and `go -C tools mod tidy -diff`.
   - The contents of `tools/` match item 2.
   - The script fails if `go env GOFLAGS` contains `-mod=mod` or `-modfile`.
   - If any check above fails, the two tools are reported FAIL and are not executed.
   - The tools are skipped only when `go list ./...` exits 0 with no output. A `go list` error is a FAIL.
   - A pinned tool that cannot run is a FAIL, not a SKIP. The script never downgrades a network error to a skip.
   - CI asserts that `PASS  staticcheck` and `PASS  govulncheck` appear in the output.
6. **Guard first.** The guard hook is tightened before, or in the same pull request as, the `verify.sh` change, with tests in `scripts/test_hooks.py` and the matching text in `docs/engineering/security.md`:
   - `go -C <dir> <subcommand>` is parsed like the plain form, so `get`, `install`, `mod init`, `mod edit`, `run pkg@version` and `env -w` are gated or denied as they are today without `-C`.
   - Hand edits to any `go.sum`, not only the root one, are denied.
   - Shell writes to any `go.mod` or `go.sum` ask.
   - `export GOFLAGS=-mod=mod` is treated like the prefix form.
   - `staticcheck.conf` is treated as a security check: adding or changing one asks.
   - `go tool` and `go -C` are not added to the no-prompt allow-list.
7. **CI cache off.** The `setup-go` step sets `cache: false`. The job that runs `verify.sh` never receives secrets or write permission, and a release build never restores a cache shared with it.
8. **Upgrades.** One tool per pull request, with an explicit tagged version, run as `cd tools && go get -tool <pkg>@<version>`, after approval. The pseudo-versions that the tools' own `go.mod` files require are a recorded exception to the "no pseudo-versions" rule; no other pseudo-version is added.
9. **Adding a tool.** A new tool needs the six dependency questions answered and human approval. `golangci-lint` is present in the agent image but is not adopted.
10. **What approval means.** Approving a tool dependency approves its execution without a prompt in every agent session, developer checkout and CI run, because `verify.sh` is allow-listed. The approval moment is the review of the `tools/` diff.

## Alternatives considered

- **`tool` directives in the root `go.mod`** (what the skills and CI comment say). Simplest commands and one `go.mod`. Not chosen:
  - The stdlib-only product module would list about ten third-party modules, several at pseudo-versions, and gain a `go.sum`, so `go list -m all` would stop answering "what does the product depend on".
  - Tool and product dependencies would share one version selection, so a linter upgrade could move a shipped dependency, and a product dependency could change what the tools are built against.
  - The root `go` line would be forced up by any tool's `go` line.
  - Module-level scanners and licence review could not separate executed tools from linked code.
  - `golang.org/x/telemetry` would appear in the product's requirements.
- **Root-level `tools.mod` used with `-modfile`.** Not a second directory, but `go mod tidy -modfile=tools.mod` treats the whole repository as that module.
- **`go run pkg@version` pinned in `verify.sh` and CI.** Nothing enters any `go.mod`. Not chosen: there is no committed `go.sum` for the transitive graph, so changes are not reviewable in a diff, and integrity depends on the environment at run time. Its execution exposure is the same as the chosen option's.
- **`go install pkg@version` in CI only.** Local runs would keep skipping, so "verified" would differ by environment.
- **One tools module per tool.** Each tool gets exactly its author's build list, at the cost of two more files. With one shared module staticcheck is built against `x/tools` v0.53.0, not the v0.51.0 it declares. Adopt per-tool modules if that causes a failure.
- **Defer pinning.** The gate is cheapest to introduce while there are zero findings.

Dependency questions:

| Question | staticcheck v0.8.2 | govulncheck v1.10.0 |
|---|---|---|
| Need | Static analysis beyond `go vet`; already named in `verify.sh` | Required by `go-security`, the release checklist and `verify.sh`; no stdlib equivalent |
| Alternatives | `go vet` only; `golangci-lint` (far heavier); a custom multichecker | Host dependency alerts (no reachability); `osv-scanner` (another dependency) |
| Licence | MIT (verified from the module zip); executed, not linked or distributed | BSD-3-Clause with patent grant (verified); executed, not linked |
| Health | Tagged releases through 2026-10 (verified); `v0.x`; one primary maintainer | Go team; `v1.10.0` tagged 2026-11-17 (verified), 20 days before this ADR |
| Weight | See Context; build-relevant subset is known only after `go mod tidy` | See Context; includes `golang.org/x/telemetry` |
| Vulnerabilities | Not run; report a self-scan at implementation | Not run; report a self-scan at implementation |

## Consequences

### Package and module structure

- The repository has a second module, which is a `go-module-design` approval gate. The costs that skill cites (per-module tags, `replace` juggling) do not apply: it has no tags, no imports and no `replace`.
- `tools/` is a new top-level directory holding two files. It is excluded from the root `./...`.
- The root module keeps zero requirements.

### Public API and compatibility

- None. The tools module is never published or imported.
- The text of `go-module-design`, `go-dependency-management`, `verify-change`, `go-security` and `go-release-management` must change to name `tools/go.mod` and the `-modfile` invocation.

### Security and privacy

- **What is pinned.** Tool versions and their full transitive graph are pinned in a committed `go.sum`. Downloads and builds are checked against it and against `sum.golang.org`. `go mod verify` re-hashes the extracted source in the module cache; it does nothing on a cold cache. Together these give content integrity for the pinned versions. They do not show that a pinned release is trustworthy, and nothing verifies the Go build cache.
- **What is isolated.** The dependency graph is isolated from the product's; execution is not. The tools run as the same user, in the same checkout, with the same caches. In an agent session a compromised tool can reach the working tree, `.claude/` on disk and the session's credentials. In CI it runs with `contents: read`, no secrets and no artefacts.
- **Reviewability.** A tool change touches only `tools/`, so reviewers can see that shipped code did not change. `tools/`, `go.mod` and `go.sum` are added to the code-owner list in `docs/engineering/security.md`.
- **Guard gaps today** (exercised): every `go -C <dir> <subcommand>` form gets no guard decision, including `get`, `mod init`, `install pkg@latest` and `env -w`; edits to `tools/go.sum` and shell writes to any `go.mod` or `go.sum` get none; `rm tools/go.mod` gets none. Item 6 closes these, and item 5 makes a missing or altered tools module a failure.
- **Network.** `govulncheck` issues GET requests to `vuln.go.dev` for vulnerability database files. By its documentation the requests name only module paths with known vulnerabilities, not code. From the agent environment that host is blocked.
- **Telemetry.** `govulncheck` v1.10.0 starts `golang.org/x/telemetry` with crash reporting and no upload configuration (read from its source). It writes local counters of flag values and uploads nothing itself. As recalled, counters are uploaded by Go programs only after a user runs `go telemetry on`. A human acknowledges this, and the new outbound call, under the "introducing telemetry" rule.
- **Not scanned.** Root `govulncheck ./...` does not scan the tools module, and the repository has no dependency updater. A periodic scan of `tools/` is a follow-up.

### Performance and operations

- The first run downloads and builds both tools; later local runs use the build cache. CI rebuilds them on every run because its cache is off.
- An offline local run fails on the tool checks. Label it blocked, not passed.

### Testing

- The gate becomes the same locally and in CI.
- `staticcheck` and `govulncheck` change from "skipped if absent" to mandatory.
- Assumption to confirm on the first run: staticcheck v0.8.2 supports the pinned Go minor.

## Migration, rollout and rollback

1. Prerequisites: ADR 0001 is implemented. `vuln.go.dev` is allow-listed for agent sessions, or a human has chosen a distinctly labelled "blocked, not run" outcome for them. The `verify.sh` change does not merge before one of these.
2. Pull request B1: the guard changes in item 6, with tests and `docs/engineering/security.md`.
3. Pull request B2, separate from product changes as CONTRIBUTING.md requires: create `tools/go.mod`, add each tool with an approved `go get -tool`, commit `tools/go.sum`, and change `scripts/verify.sh`, `ci.yml` and the skill text together.
4. Report the full `tools/go.mod` and `tools/go.sum` diff and the self-scan output.
5. Run `./scripts/verify.sh` and `./scripts/check-framework.sh`. Confirm in CI that both tools ran and passed.

Rollback is a revert commit. `verify.sh` then returns to "skip if not installed". No product code or root `go.mod` is affected.

## Approvals required

- Acceptance of this ADR.
- Changing the guard hook, its tests, `.claude/settings.json` if touched, and `docs/engineering/security.md` (gate 6).
- Adding a second module and creating `tools/go.mod` (gate 7; `go-module-design` gate).
- Dependency `honnef.co/go/tools` v0.8.2 and its resolved transitive modules, before `go get` (gate 7).
- Dependency `golang.org/x/vuln` v1.10.0 and its resolved transitive modules, including `golang.org/x/telemetry`, before `go get` (gate 7; telemetry and outbound-call acknowledgement).
- Licence compatibility of both; a human decides.
- Changing `scripts/verify.sh` (engineering system, CONTRIBUTING.md).
- Changing `.github/workflows/ci.yml` (gate 6).
- Changing skill text under `.claude/skills/`, and `AGENTS.md` or `CLAUDE.md` if touched (gate 6).
- Egress allow-listing of `vuln.go.dev` for agent sessions (infrastructure, human).
- Push, pull request, merge (gates 10 and 1).

## Assumptions still to confirm

- Go 1.27 behaves like go1.24.7 for the `-modfile`, `go tool` and `go mod verify` behaviour verified above.
- staticcheck v0.8.2 supports Go 1.27.
- What `setup-go` v7.1.0 caches and how GitHub scopes caches between pull requests and `main`.
- Telemetry upload behaviour once a user opts in, and what `vuln.go.dev` logs.
- The build-relevant subset of the tool graph, unknown until `go mod tidy` runs.

## Decision record

- [x] Accepted (by, date): Product Owner, 2026-12-07

## Related

- Depends on ADR 0001.
- Security review by the security-engineer agent, 2026-12-07: "accept with required changes". Decision items 2, 4, 5, 6, 7 and 10 and the "Security and privacy" section carry those changes.
- Changes the guidance in `.claude/skills/go-module-design/SKILL.md` and `.claude/skills/go-dependency-management/SKILL.md`, and the comment in `.github/workflows/ci.yml`.
