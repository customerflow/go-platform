# Feature request (example)

> Illustration only. This request has not been made for this platform. It shows how to fill in `docs/engineering/templates/feature-request.md`.

## Problem
When an operator looks at a running service built on the platform, there is no reliable way to tell which version and commit it was built from. Incident reports currently say "whatever was deployed on Tuesday".

## Desired outcome
Every binary built from the platform can report its version, commit, and build time, on the command line and to code that asks for it.

## Users and permissions
- Operators running a binary, with shell access to the host.
- Service authors who want to log or expose build information.

No tenant data or permissions are involved. Build information is not secret.

## Scope
- A way for a binary to obtain its own version, commit, dirty flag, and Go version.
- A `--version` flag convention for binaries in this repository.
- Documentation with a runnable example.

## Non-goals
- An HTTP endpoint that exposes build information. That is a separate request.
- Changing how releases are tagged or built.
- Reporting dependency versions.

## Acceptance criteria
- [ ] 1. Given a binary built from a tagged commit in a clean tree, the reported version is that tag.
- [ ] 2. Given a binary built from an untagged commit, the reported version identifies the commit.
- [ ] 3. Given a binary built from a tree with uncommitted changes, the report says the tree was dirty.
- [ ] 4. Given a binary built without version control information, the report says the version is unknown and does not fail.
- [ ] 5. The package's documentation includes a runnable example that passes under `go test`.

## Edge cases
- Built with `go run` or inside a test, where version control information may be absent.
- Built from a source archive with no `.git` directory.

## Constraints
Standard library only. No change to the release process. No new build flags that every caller must remember.

## Open questions
- Should the version string follow the module version format or the Git describe format?
