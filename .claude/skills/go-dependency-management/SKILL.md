---
name: go-dependency-management
description: Go dependency management - evaluating, adding, upgrading and removing module requirements, go.sum integrity, tool dependencies, vulnerability and licence checks. Use before running go get, editing go.mod requirements, or reviewing a dependency change.
---

# Dependency management

Every dependency is code you did not review, run with your privileges, on a schedule you do not control. The standard library is the default answer.

## Approval gate

Adding a dependency, replacing one, or taking a major-version upgrade needs explicit human approval **before** `go get` is run. This repository's permission settings make `go get` and `go install` prompt for that reason. Patch and minor upgrades of existing dependencies still go through a pull request like any change.

## Before proposing a dependency

Answer these in the plan or pull request. If you cannot, do not propose it.

1. **Need.** What is it for, and why is the standard library not enough? Would copying thirty lines do?
2. **Alternatives.** What else was considered?
3. **Licence.** Which licence, and is it compatible with this repository's? Licence compatibility is decided by a human.
4. **Health.** Recent releases, responsive maintainers, tagged versions, a `v1` or later?
5. **Weight.** What does it pull in? Check the transitive graph.
6. **Vulnerabilities.** What does `govulncheck` say with it added?

## Commands

```bash
go get example.com/mod@v1.4.2   # always an explicit version; needs approval
go mod tidy                     # sync go.mod and go.sum with imports; review the diff
go mod verify                   # downloads match go.sum
go mod why -m example.com/mod   # which import chain requires it
go mod graph                    # the full requirement graph
go list -m -u all               # available upgrades
govulncheck ./...               # known vulnerabilities reachable from this code
```

## Rules

- **Pin tagged releases.** No `@latest`, branch names, or pseudo-versions in a committed `go.mod` when a tag exists.
- **`go.sum` is committed and never edited by hand.**
- **No `replace` directives** on the main branch without a recorded reason and an owner for removing it.
- **Never bypass verification**: no `GOSUMDB=off`, `GONOSUMDB`, `GOINSECURE`, or `GOFLAGS=-mod=mod`. Private module configuration (`GOPRIVATE`) is set up by a human.
- **CI builds with the committed files.** A build that needs to change `go.mod` or `go.sum` fails.
- **Tools are dependencies too.** Track them with `tool` directives in `go.mod` (Go 1.24+) and run them with `go tool <name>`, so their versions are pinned and reviewed. Do not `go install tool@latest` in scripts or CI.
- **Vendoring** is an architecture decision; do not run `go mod vendor` without an ADR.
- **Remove what is unused.** `go mod tidy` drops it; check that the diff shows only what you expect.

## Upgrading

1. One dependency per change for anything beyond a patch release.
2. Read the release notes and changelog between the two versions.
3. `go get example.com/mod@vX.Y.Z`, then `go mod tidy`.
4. Run `./scripts/verify.sh` and `govulncheck ./...`.
5. Report what changed in `go.mod` and `go.sum`, including indirect requirements that moved.

Go selects the *minimum* version that satisfies every requirement, so nothing upgrades unless a `go.mod` in the graph asks for it. Upgrading one module can raise others; read the whole diff.

## Responding to a vulnerability

`govulncheck` reports whether the vulnerable symbol is actually reachable. If it is: upgrade to the fixed version, or remove the call path, and say which. If it is not reachable, record that and still schedule the upgrade. Do not suppress a finding to get a green check.

## Checklist

- [ ] The dependency change was approved before `go get` ran.
- [ ] The six questions are answered in the plan or pull request.
- [ ] An explicit tagged version is pinned.
- [ ] `go mod tidy` leaves no further diff and `go mod verify` passes.
- [ ] `govulncheck ./...` output is reported.
- [ ] The `go.mod` / `go.sum` diff contains nothing unexplained.

## Related skills

`go-module-design`, `go-security`, `go-release-management`.
