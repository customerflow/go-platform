# ADR 0002: Pin verification tools in a separate tools module

## Status

Proposed

## Date

2026-12-07

## Context

`scripts/verify.sh` runs `staticcheck` and `govulncheck` only if they are on `PATH`, and neither is installed in the agent environment (verified). The check is skipped locally, and CI and local runs can differ. A comment in `.github/workflows/ci.yml` says to "pin them with go.mod tool directives in the module phase rather than installing @latest here". `go-module-design` and `go-dependency-management` say tools are tracked with `tool` directives and run through `go tool`.

Verified facts:

- Latest versions on proxy.golang.org: `honnef.co/go/tools` v0.8.2 (tag 2026.2.2, 2026-10-12) and `golang.org/x/vuln` v1.10.0 (2026-11-17). Both declare `go 1.26.0`.
- staticcheck v0.8.2 requires `golang.org/x/tools` v0.51.0, `x/mod` v0.41.0, `x/sync` v0.23.0, `x/exp` and `x/exp/typeparams` at pseudo-versions, `github.com/BurntSushi/toml` at a pseudo-version, and `google/go-cmp`.
- govulncheck v1.10.0 requires `x/tools` v0.53.0, `x/mod` v0.43.0, `x/sync` v0.25.0, `x/sys` v0.50.0, `golang.org/x/telemetry` at a pseudo-version, and test-only modules.
- Scratch experiment on go1.24.7, local fake tool, no downloads:
  - `go tool -modfile=tools/go.mod <tool> ./...` run from the root works.
  - The tool runs in the root directory and its child `go` commands see the root module.
  - The root `go.mod` is unchanged and no root `go.sum` appears.
  - Root `go list ./...` excludes `tools/`.
  - `go -C tools mod tidy -diff` and `go -C tools mod verify` work.
  - Tool requirements appear as `// indirect`.
  - With `-modfile`, the `go` line of `tools/go.mod`, not the root's, selects the toolchain.
- `vuln.go.dev` is refused by the egress proxy in the agent environment (403). `proxy.golang.org` and `sum.golang.org` answer 200.

Forces: "standard library first, every dependency needs human approval"; the ADR 0001 invariant that the root has no requirements; supply-chain review must be able to tell tool code from shipped code.

## Decision

1. **A nested tools module.** `tools/go.mod` declares `module github.com/customerflow/go-platform/tools`. It contains no Go files, is never tagged, and is never imported. It is a lock file for development tools.
2. **Tools.** It holds `tool` directives for `honnef.co/go/tools/cmd/staticcheck` at v0.8.2 and `golang.org/x/vuln/cmd/govulncheck` at v1.10.0. `tools/go.sum` is committed.
3. **Same Go lines.** `tools/go.mod` carries the same `go` and `toolchain` lines as the root `go.mod`. They change in the same pull request.
4. **Invocation.** Tools run from the repository root as `go tool -modfile=tools/go.mod staticcheck ./...` and `go tool -modfile=tools/go.mod govulncheck ./...`.
5. **`verify.sh`.** The two `command -v` blocks are replaced. When `tools/go.mod` exists the script runs:

   ```bash
   run "tools: go lines match" diff <(grep -E '^(go|toolchain) ' go.mod) <(grep -E '^(go|toolchain) ' tools/go.mod)
   run "tools: go mod verify" go -C tools mod verify
   run "tools: go mod tidy" go -C tools mod tidy -diff
   run "staticcheck" go tool -modfile=tools/go.mod staticcheck ./...
   run "govulncheck" go tool -modfile=tools/go.mod govulncheck ./...
   ```

   The last two run only when the module has packages. A pinned tool that cannot run is a FAIL, not a SKIP.
6. **Upgrades.** One tool per pull request, with an explicit tagged version, run as `cd tools && go get -tool <pkg>@<version>`, after approval.
7. **Adding a tool.** A new tool needs the six dependency questions answered and human approval. `golangci-lint` is present in the agent image but is not adopted.

## Alternatives considered

- **`tool` directives in the root `go.mod`** (what the skills and CI comment say). Simplest commands and one `go.mod`. Not chosen:
  - The stdlib-only product module would list about ten third-party modules, several at pseudo-versions, and gain a `go.sum`, so `go list -m all` would stop answering "what does the product depend on".
  - Tool and product dependencies would share one version selection, so a linter upgrade could move a shipped dependency, and a product dependency could change what the tools are built against.
  - The root `go` line would be forced up by any tool's `go` line.
  - Module-level scanners and licence review could not separate executed tools from linked code.
  - `golang.org/x/telemetry` would appear in the product's requirements.
- **Root-level `tools.mod` used with `-modfile`.** Not a second directory, but `go mod tidy -modfile=tools.mod` treats the whole repository as that module.
- **`go run pkg@version` pinned in `verify.sh` and CI.** Nothing enters any `go.mod`. Not chosen: there is no committed `go.sum` for the transitive graph, so changes are not reviewable in a diff. The allow-listed `verify.sh` would also download and run external code that the guard asks about when typed directly.
- **`go install pkg@version` in CI only.** Local runs would keep skipping, so "verified" would differ by environment.
- **One tools module per tool.** Each tool gets exactly its author's build list, at the cost of two more files. Adopt only if the shared graph causes a failure.
- **Defer pinning.** The gate is cheapest to introduce while there are zero findings.

Dependency questions:

| Question | staticcheck v0.8.2 | govulncheck v1.10.0 |
|---|---|---|
| Need | Static analysis beyond `go vet`; already named in `verify.sh` | Required by `go-security`, the release checklist and `verify.sh`; no stdlib equivalent |
| Alternatives | `go vet` only; `golangci-lint` (far heavier); a custom multichecker | Host dependency alerts (no reachability); `osv-scanner` (another dependency) |
| Licence | MIT, from memory, unverified; executed, not linked or distributed | BSD-3-Clause, from memory, unverified; executed, not linked |
| Health | Tagged releases through 2026-10 (verified); `v0.x`; one primary maintainer | Go team; `v1.10.0` tagged 2026-11-17 (verified) |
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

- Tool versions and their full transitive graph are pinned in a committed `go.sum` and checked by `go mod verify` on every run.
- A tool change touches only `tools/`, so reviewers can see that shipped code did not change.
- `govulncheck` contacts `vuln.go.dev` at run time. From the agent environment that host is blocked, so the check would fail locally until a human allow-lists it.
- `govulncheck` depends on `golang.org/x/telemetry`. As recalled, the default mode writes local counters and uploads nothing unless a user opts in. A human should acknowledge this under the "introducing telemetry" rule.
- Guard gaps found by reading `.claude/hooks/guard.py`, not exercised:
  - The subcommand is taken as the first argument, so `go -C <dir> get` and `go -C <dir> mod init` are not recognised. Implementation should use `cd tools && go get ...` so the approval prompt fires.
  - Hand edits are denied only for the root `go.sum`, not `tools/go.sum`.

### Performance and operations

- The first run downloads and builds both tools; later runs use the build cache.
- CI needs `cache-dependency-path: tools/go.sum`, because the root has no `go.sum`.
- An offline local run fails on the tool checks. Label it blocked, not passed.

### Testing

- The gate becomes the same locally and in CI.
- `staticcheck` and `govulncheck` change from "skipped if absent" to mandatory.
- Assumption to confirm on the first run: staticcheck v0.8.2 supports the pinned Go minor.

## Migration, rollout and rollback

1. Prerequisite: ADR 0001 is implemented. A human resolves `vuln.go.dev` reachability for agent sessions, or chooses how a blocked run is reported.
2. In its own pull request, separate from product changes as CONTRIBUTING.md requires: create `tools/go.mod`, add each tool with an approved `go get -tool`, commit `tools/go.sum`, and change `scripts/verify.sh`, `ci.yml` and the skill text together.
3. Report the full `tools/go.mod` and `tools/go.sum` diff and the self-scan output.
4. Run `./scripts/verify.sh` and `./scripts/check-framework.sh`. Confirm in CI that both tools ran and passed.

Rollback is a revert commit. `verify.sh` then returns to "skip if not installed". No product code or root `go.mod` is affected.

## Approvals required

- Acceptance of this ADR.
- Adding a second module and creating `tools/go.mod` (gate 7; `go-module-design` gate).
- Dependency `honnef.co/go/tools` v0.8.2 and its resolved transitive modules, before `go get` (gate 7).
- Dependency `golang.org/x/vuln` v1.10.0 and its resolved transitive modules, including `golang.org/x/telemetry`, before `go get` (gate 7; telemetry acknowledgement).
- Licence compatibility of both; a human decides.
- Changing `scripts/verify.sh` (engineering system, CONTRIBUTING.md).
- Changing `.github/workflows/ci.yml` (gate 6).
- Changing skill text under `.claude/skills/`, and `AGENTS.md` or `CLAUDE.md` if touched (gate 6).
- Egress allow-listing of `vuln.go.dev` for agent sessions (infrastructure, human).
- Optional: tightening `guard.py` with tests in `scripts/test_hooks.py` and `docs/engineering/security.md` (gate 6).
- Push, pull request, merge (gates 10 and 1).

## Assumptions still to confirm

- The tool licences and the `golang.org/x/telemetry` default mode.
- With a real downloaded tool, `-modfile=tools/go.mod` uses `tools/go.sum`.
- staticcheck v0.8.2 supports Go 1.27.
- No security-engineer review of this proposal has been run.

## Decision record

- [ ] Accepted (by, date):

## Related

- Depends on ADR 0001.
- Changes the guidance in `.claude/skills/go-module-design/SKILL.md` and `.claude/skills/go-dependency-management/SKILL.md`, and the comment in `.github/workflows/ci.yml`.
