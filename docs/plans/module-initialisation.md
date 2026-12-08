# Implementation plan: Module initialisation

## Status

In progress

## Base branch

`main`

## Problem and outcome

The repository has an accepted module design ([ADR 0001](../adr/0001-module-initialisation.md)) but no `go.mod` and no Go code. `./scripts/verify.sh` and the CI "Go" job therefore report every Go check as SKIP, and the pipeline has never run on real code. Several documents state that there is no `go.mod`, and `AGENTS.md` and `CONTRIBUTING.md` tell agents not to write Go.

After this change the module exists exactly as ADR 0001 specifies, with one small standard-library package, `internal/buildinfo`. The gate and CI then run gofmt, the module checks, vet, build and race tests on real code, and no document contradicts the repository. Nothing becomes importable, no dependency is added, and nothing is published.

Users of this change are the platform's engineers and agents, and the Product Owner who approves it. There is no end user yet.

Out of scope:

- Verification tool pinning: `tools/go.mod`, `scripts/verify.sh`, `.github/workflows/ci.yml`, the guard hook and skill text. That is [ADR 0002](../adr/0002-verification-tool-pinning.md), implemented in its own pull requests.
- `cmd/`, any binary, a version flag, or any HTTP or log exposure of build information.
- Any dependency, `require` block or `go.sum`; any package outside `internal/`.
- Any tag, release or deployment; the licence choice.
- Database, authentication, HTTP and Redis areas.
- Editing ADR 0001, the guard hook, permissions or the approval gates.

## Acceptance criteria

`<base>` is `main`.

**Module**

1. `cat go.mod` shows exactly the directives `module github.com/customerflow/go-platform`, `go 1.27.0` and `toolchain go1.27.4`, and nothing else. The patch is the latest 1.27 release on implementation day, confirmed by the Product Owner; it is 1.27.4 as of 2026-12-07.
2. `grep -cE '^(require|replace|exclude|tool|retract)([[:space:]]|\()' go.mod` prints `0`. (Corrected on 2026-12-08 with the Product Owner's approval: the original pattern had no anchor after the keyword, so `tool` matched the required `toolchain` line and the command printed `1`.) `test ! -e go.sum && test ! -e go.work && test ! -d vendor` succeeds.
3. `go list ./...` prints exactly `github.com/customerflow/go-platform/internal/buildinfo`. `go list -m all` prints exactly `github.com/customerflow/go-platform`.
4. `git ls-files '*.go'` prints exactly `internal/buildinfo/buildinfo.go`, `internal/buildinfo/buildinfo_test.go` and `internal/buildinfo/doc.go`.
5. `go list -deps -test -f '{{if not .Standard}}{{.ImportPath}}{{end}}' ./...` prints nothing outside `github.com/customerflow/go-platform/internal/buildinfo` and its test variants.

**Package behaviour** (each decided by a named case of `TestFromBuildInfo`, run with `go test -race -count=1 -v ./internal/buildinfo/`)

6. Build information unavailable (`ok` false, or a nil pointer): `Version` is `devel`, every other field is its zero value, and there is no panic.
7. Build information with no VCS settings (the state under `go test`, `go run` and `-buildvcs=false`): `Revision` is empty, `Time` is zero and `Modified` is false.
8. VCS revision present and tree clean: `Revision` is the full hash verbatim and `Modified` is false.
9. VCS revision present and tree modified: `Modified` is true, and `Version` keeps the suffix the Go command wrote.
10. Main module version present (a tag or a pseudo-version): reported verbatim.
11. Main module version empty or `(devel)`: `Version` is `devel`.
12. `GoVersion` is taken from the build information and reported verbatim.
13. `vcs.time` in RFC 3339 form is reported as that instant. A missing or malformed `vcs.time` gives the zero time, and a `vcs.modified` value other than exactly `true` gives false, without affecting the other fields.
14. Settings unrelated to VCS do not change any result. The package does not assume Git.
15. `TestRead` calls `Read` in the test binary: it returns without panicking, `Version` is not empty, and `GoVersion` equals `runtime.Version()`.
16. The mapping function takes its input as arguments and performs no I/O. Its tests use no clock, network, filesystem, environment variable or `os/exec` (inspection of `buildinfo_test.go`).
17. `grep -nE '^(var |func init\()' internal/buildinfo/buildinfo.go internal/buildinfo/doc.go` prints nothing.
18. `go doc -all ./internal/buildinfo` shows a package comment and a doc comment on every exported identifier. The comments state the value used for each unknown fact.

**Gate and CI**

19. `./scripts/verify.sh` exits 0 and prints `verify: OK`, with `PASS` for `gofmt`, `go mod verify`, `go mod tidy`, `go vet`, `go build` and `go test`. Its only `SKIP` lines are `staticcheck` and `govulncheck` ("not installed"). The `----  toolchain:` line reads `go1.27.4`.
20. `git status --porcelain` is identical before and after running the gate, so it creates no `go.sum` and changes no file.
21. After the human-approved push, the CI "Go" job log shows the "Set up Go" step ran, the same results as criterion 19, and `----  toolchain: go version go1.27.4`. The "Framework" job passes. Until the push this criterion is reported as NOT RUN.
22. `./scripts/check-framework.sh` and `python3 scripts/test_hooks.py` both exit 0.

**Documentation**

23. `grep -rnE 'no .go\.mod.|skipped until go\.mod exists|No decisions have been recorded yet' README.md CONTRIBUTING.md AGENTS.md CLAUDE.md docs/adr/README.md docs/engineering/architecture.md` prints nothing.
24. `README.md`: the Status paragraph says the module and `internal/buildinfo` exist, links ADR 0001, and still says each platform area starts only after human approval. The Commands comment describes what the gate runs, without "skipped". The layout block lists `go.mod` and `internal/`. Open items no longer lists "Module path and Go version" and still lists the licence, branch protection and security contact. The install step says the required Go version is the one named in `go.mod`.
25. `CONTRIBUTING.md` no longer forbids Go code or `go.mod`. It still says a new package needs an approved plan and that a dependency or any `go.mod` change needs approval.
26. The `AGENTS.md` diff is confined to "Repository state". The new text still says each further platform area, any binary under `cmd/` and any dependency is a separately approved phase. `git diff <base> -- AGENTS.md` shows no change to "Approval gates", "Never" or "Safety boundaries".
27. The `CLAUDE.md` diff is the one Commands comment, with the same wording as the README's.
28. `docs/engineering/architecture.md`: the structure tree lists `go.mod` and `internal/buildinfo/`, and "Not included" no longer says there is no `go.mod` or no packages. It still says there are no database, authentication, HTTP or Redis modules and no binary.
29. `docs/adr/README.md` lists ADR 0001 as Accepted and ADR 0002 with its actual status.
30. `grep -rn '1\.27\.4' --include='*.md' .` matches only files under `docs/adr/` and this plan, so a patch bump stays a one-line change to `go.mod`.

**Invariants**

31. `git diff --name-only <base>...HEAD` is a subset of: `go.mod`, the three files in criterion 4, `README.md`, `CONTRIBUTING.md`, `AGENTS.md`, `CLAUDE.md`, `docs/adr/README.md`, `docs/engineering/architecture.md`, the two ADR files and this plan. The implementation commits do not change either ADR file. Nothing under `scripts/`, `.github/`, `.claude/` or `examples/` changes, and `LICENSE` is unchanged.
32. `ls -d cmd pkg api migrations tools internal/platform Makefile Dockerfile 2>/dev/null` prints nothing, and there is no `.go` file at the repository root.
33. `git tag --points-at HEAD` prints nothing, and `git tag --list` is identical before and after.
34. The completion report shows that `go get`, `go install`, `go mod init` and `go env -w` were not run, and that `GOTOOLCHAIN`, `GOFLAGS`, `GOSUMDB` and `GOPROXY` were left at their defaults.

## Existing behavior and affected packages

- No `go.mod`, no `.go` file, no package (verified: `git ls-files`).
- `./scripts/verify.sh` prints one SKIP for all Go checks and `verify: OK`. With a `go.mod` it runs `gofmt -l`, `go mod verify`, `go mod tidy -diff`, then `go vet`, `go build` and `go test -race -count=1` when a package exists, then `staticcheck` and `govulncheck` only if installed (verified by reading the script).
- The CI "Go" job detects `go.mod`, installs Go from it with `setup-go`, and runs the same script (verified in `.github/workflows/ci.yml`).
- `./scripts/check-framework.sh` asserts nothing about `go.mod` being absent. Its secret scan will include the new `.go` files. It rejects Markdown that backticks a hyphenated name starting with "go" and a hyphen unless it is a skill or the repository name (verified by reading `scripts/check_framework.py`).
- The agent environment has Go 1.24.7 with `GOTOOLCHAIN=auto`, `gcc`, and `CGO_ENABLED=1` (verified).

## Proposed design

The durable decisions are in [ADR 0001](../adr/0001-module-initialisation.md), accepted on 2026-12-07. This plan settles the package surface that the ADR left to it.

`go.mod` is written directly with the content in ADR 0001 item 3. `go mod init` is not used, because it may write a different `go` line.

`internal/buildinfo` uses `runtime/debug` and `time` only. It has no package-level variable and no `init`.

```go
// Info describes how the running binary was built.
type Info struct {
	Version   string    // main module version, or "devel" when the build has none
	Revision  string    // full VCS commit hash, or "" when the build was not stamped
	Time      time.Time // commit time, or the zero time when unknown
	Modified  bool      // whether the build came from a tree with uncommitted changes
	GoVersion string    // Go toolchain that built the binary, or "" when unknown
}

// Read returns the build information embedded in the running binary.
func Read() Info

// unexported, pure
func fromBuildInfo(bi *debug.BuildInfo, ok bool) Info
```

`Read` is `return fromBuildInfo(debug.ReadBuildInfo())`. There is no `String` method, no error return and no interface.

| Field | Source | Rule |
|---|---|---|
| `Version` | `bi.Main.Version` | Verbatim. Empty and `(devel)` become `devel`. Never empty. |
| `Revision` | setting `vcs.revision` | Verbatim. Absent gives empty. |
| `Time` | setting `vcs.time` | Parsed as RFC 3339 and converted to UTC (added after code review, approved by the Product Owner on 2026-12-08). Absent or malformed gives the zero time. |
| `Modified` | setting `vcs.modified` | True only for the exact value `true`. |
| `GoVersion` | `bi.GoVersion` | Verbatim. |

`Time` and `Modified` go beyond the three facts ADR 0001 item 6 names (version, revision, Go version). `Modified` is included because a revision alone misidentifies a build made from uncommitted changes. `Time` is the commit time from the same VCS stamp, not the build time.

Tests, in `buildinfo_test.go`:

- `TestFromBuildInfo`, table-driven, with the cases `not available`, `nil info reported as available`, `info present but not ok`, `test binary`, `devel placeholder`, `tagged clean`, `pseudo dirty`, `no vcs settings`, and `malformed values`.
- `TestRead`, the smoke test in criterion 15.
- No `Example` test: the output of `Read` differs per build, so it cannot be asserted.

A sketch of this design passed `gofmt -l`, `go vet` and `go test -race -count=1` on Go 1.24.7 in a scratch directory. On 1.27.4 that is an assumption until the implementation runs.

## Package and module impact

- New module: `github.com/customerflow/go-platform`, `go 1.27.0`, `toolchain go1.27.4`. No requirements, no `go.sum`.
- New package: `internal/buildinfo`. No import edges to other packages in the module, because there are none.
- No exported API outside `internal/`. No dependency.

## Data model and migration

None.

## API/events/contracts

None. No wire format, no HTTP surface, no event.

## Consumer-facing surface

No client-visible surface. The documentation changes are the consumer-facing part, owned by the frontend-engineer:

| File | Change |
|---|---|
| `README.md` | Status paragraph; install step points at the `toolchain` line of `go.mod`; layout block gains `go.mod` and `internal/`; Commands comment; remove the "Module path and Go version" open item. |
| `CONTRIBUTING.md` | Replace the sentence that forbids Go code with the current state. |
| `AGENTS.md` | "Repository state" only: the module exists with one package; further areas, binaries and dependencies remain separately approved phases. |
| `CLAUDE.md` | The one Commands comment. |
| `docs/adr/README.md` | Replace "No decisions have been recorded yet" with an index of the ADRs and their statuses. |
| `docs/engineering/architecture.md` | Structure tree and "Not included". |

Left as they are, because they are conditional and stay true: the notice in `.github/workflows/ci.yml` that prints only without a `go.mod`, the header comment and skip message in `scripts/verify.sh`, and the skill text in `verify-change` and `go-module-design`. ADR 0002's pull request owns those files. `examples/engineering/plan.example.md` is a labelled illustration and is not changed.

## Security and privacy

- No secrets, no personal data, no authentication or authorization behaviour, no telemetry.
- Build information is not exposed through any interface in this change. A commit hash of a public repository is not sensitive.
- The one security-relevant action is obtaining the Go 1.27.4 toolchain. With `GOTOOLCHAIN=auto` the first `go` command after `go.mod` exists downloads the module `golang.org/toolchain` for 1.27.4 from proxy.golang.org, checks it against sum.golang.org, and runs it. No prompt appears, because the triggering commands are allow-listed. That is why it is a named human step (H1) below.
- Static analysis and vulnerability scanning are not part of this change: `staticcheck` and `govulncheck` remain SKIP until ADR 0002 is implemented.
- `/cf-security-review` runs on the finished change.

## Tasks and ownership

Sequential, on one branch. The change is about 150 lines of Go and six document edits, and `go.mod` blocks everything after it.

| Task | Owner | Packages/files | Dependencies | Acceptance check |
|---|---|---|---|---|
| H1. Decide how the session gets Go 1.27.4, and confirm 1.27.4 is still the latest 1.27 patch | Human | None | Plan approval | Recorded under "Additional approvals required" |
| T1. Create the module | backend-engineer | `go.mod` | H1; approval at the moment of writing | Criteria 1, 2; `go version` output reported in full |
| T2. Add the package, test first | backend-engineer | `internal/buildinfo/doc.go`, `buildinfo.go`, `buildinfo_test.go` | T1 and a working 1.27.4 toolchain | Criteria 3 to 18 |
| T3. Update the documents | frontend-engineer | `README.md`, `CONTRIBUTING.md`, `AGENTS.md`, `CLAUDE.md`, `docs/adr/README.md`, `docs/engineering/architecture.md` | T2; approval for `AGENTS.md` and `CLAUDE.md` | Criteria 23 to 30 |
| T4. Run the test plan and report | backend-engineer | None | T3 | Criteria 19, 20, 22, 31 to 34 |

After T4: `/verify-change` (qa-engineer), `/cf-security-review` (security-engineer) and `/review-change` (code-reviewer), each with this plan file.

If the toolchain download is refused, every `go` command in the checkout fails. The implementation then stops and reports the change as blocked. It does not lower the `go` line, set `GOTOOLCHAIN`, or fetch the toolchain another way.

## Test plan

```bash
git branch --show-current && git status --short
go version
go test -race -count=1 -v ./internal/buildinfo/
go vet ./internal/buildinfo/
go doc -all ./internal/buildinfo
go list ./...
go list -m all
go list -deps -test -f '{{if not .Standard}}{{.ImportPath}}{{end}}' ./...
test ! -e go.sum && echo "no go.sum"
./scripts/verify.sh
./scripts/check-framework.sh
python3 scripts/test_hooks.py
```

Expected from `./scripts/verify.sh`: six PASS (`gofmt`, `go mod verify`, `go mod tidy`, `go vet`, `go build`, `go test`), two SKIP (`staticcheck`, `govulncheck`), `verify: OK`, exit 0. That shape was observed with a copy of the script on a scratch module under Go 1.24.7.

Not provable in this change: the behaviour of `Read` in a VCS-stamped binary. Test binaries carry no VCS stamp and no binary is in scope, so criteria 8 to 10 are proven on the pure function with constructed input.

## Rollout and rollback

1. Implement on the task branch; run the test plan.
2. After approval, push and open the pull request. In the first CI run, check that the "Go" job ran the checks and that its toolchain line shows go1.27.4. If CI installs a different version, stop and ask: ADR 0001 names a single-line `go 1.27.4` form as the fallback, and changing the lines needs a fresh approval.
3. A human merges. No deployment, no tag, no data migration.

Rollback is a revert commit. Nothing is published by this change.

## Risks and open questions

Risks:

- The toolchain zip download through the agent proxy is untested; only module metadata was fetched from proxy.golang.org.
- How `setup-go` v7.1.0 treats a `toolchain` line, and whether its cache step only warns when there is no `go.sum`, are assumptions. A failure there needs a `.github/` change, which is outside this plan.
- `verify.sh` runs the `gofmt` on `PATH`, which stays the 1.24.7 binary locally after the toolchain switch, while CI uses 1.27.4's. No difference is expected for this code.
- Newer `go vet` analyzers in 1.27 may report something 1.24.7 did not.
- If the pinned toolchain is unreachable, `verify.sh` prints a misleading "the module has no packages yet" skip beside the failure. The overall result is still FAILED.
- `Read` has no production caller until the first binary exists. ADR 0001 accepts this.

Questions put to the Product Owner, each with a recommendation. The plan was approved as written on 2026-12-07, so the recommended answers to questions 2 to 4 stand; they are the design above. Question 1 is step H1 and is answered at the start of implementation.

1. **How does the agent session get Go 1.27.4?** Recommended: approve a one-time, checksum-verified auto-download for the implementation session. Installing it in the environment's setup script is the longer-term answer, but go.dev is not reachable from the environment today.
2. **May this pull request edit `AGENTS.md` and `CLAUDE.md` alongside product code?** CONTRIBUTING.md says engineering-system changes go in their own pull request. Recommended: a narrow exception limited to the two factual corrections in criteria 26 and 27, because otherwise `main` would tell every agent not to create Go code while Go code exists. To leave `CLAUDE.md` for ADR 0002's pull request instead, drop criterion 27.
3. **Should `Info` carry `Time` and `Modified`, beyond the three facts ADR 0001 names?** Recommended: yes, as designed above.
4. **Do the ADR files and this plan travel in the same pull request as the implementation?** They are already committed on the task branch. Recommended: yes, one pull request.

## Additional approvals required

- Creating `go.mod`: module path, `go` line and `toolchain` line (gate 7), at the moment T1 writes the file.
  - Approved by the Product Owner on 2026-12-07, immediately before T1 wrote the file.
- Obtaining the Go 1.27.4 toolchain in the agent session (gate 7, installing tools): H1.
  - H1 decided by the Product Owner on 2026-12-07, at the start of implementation: 1.27.4 confirmed as the latest 1.27 patch (highest stable `linux-amd64` entry in the `golang.org/toolchain` version list on proxy.golang.org), and a one-time, checksum-verified auto-download approved for the implementation session.
- Editing `AGENTS.md` and `CLAUDE.md` (gate 6), at the moment of each edit.
  - Both edits approved by the Product Owner on 2026-12-07, with the exact replacement text shown, immediately before each was made.
  - A second `AGENTS.md` edit, adding "any new package" to the same paragraph after both reviews noted the gap, approved by the Product Owner on 2026-12-08.
- Pushing the branch and opening the pull request (gate 10).
  - Pushes of this task branch approved by the Product Owner, each immediately before it was made: the four implementation commits on 2026-12-07, after QA, the security review and the code review; the review follow-up commits on 2026-12-08. No pull request has been opened.
- Merging the pull request (gate 1).
- If needed: switching to the single-line `go 1.27.4` form after the first CI run (gate 7).

Not triggered: no dependency, no public API (gate 8), no tag (gate 9), no migration, no deployment, no `.github/`, `.claude/` or `scripts/` change.

## Human approvals

- [x] Plan approved (by, date): Product Owner, 2026-12-07
- [ ] Merge approved (by, date):
- [ ] Deployment approved (by, date):
