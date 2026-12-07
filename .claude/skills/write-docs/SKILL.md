---
name: write-docs
description: Documentation. Write or update documentation for a package, an API, or this repository - doc comments, runnable examples, README, changelog - and verify it against the code. Use when behavior or interfaces changed, or documentation is missing or wrong.
argument-hint: "<what to document: a package path, a feature, or a document>"
---

# Documentation

Subject: $ARGUMENTS

If the subject is empty, ask for it before doing anything else.

## 1. Establish what is true

Documentation describes the code as it is, so read the code first: the exported API (`go doc -all ./path/to/pkg` when a `go.mod` exists), the tests, the relevant ADRs in `docs/adr/`, and the plan in `docs/plans/` if one produced the change. Note every statement you could not confirm in the code; do not document a guess as a fact.

## 2. Choose the owner

| Documentation | Owner |
|---|---|
| Doc comments on changed code | The agent that changed the code |
| Package docs, runnable examples, API reference, `examples/` | frontend-engineer |
| Product-facing documentation, user-visible behavior | product-manager |
| ADRs | architect, through `/design-architecture` |
| `docs/engineering/`, `AGENTS.md`, `CLAUDE.md`, `.claude/` | Changes need human approval; see below |

One owner per file at a time.

## 3. Write

Follow `go-documentation`:

- Doc comments state the contract: behavior, errors, concurrency safety, ownership, zero value.
- New public behavior gets a runnable `Example` with an `// Output:` comment.
- README and other prose are written for a reader who was not in the conversation: complete sentences, defined terms, exact commands that were actually run.
- User-visible changes get an entry under "Unreleased" in `CHANGELOG.md`, once that file exists.
- Change only documentation. If the code is wrong, report it; fix it through `/fix-bug`.

## 4. Validate

1. Every command in the changed documentation was run and behaves as written, or is marked as not run.
2. Every relative link and file path in the changed documentation resolves.
3. With a `go.mod` present: `gofmt -l .` lists nothing, `go vet ./...` is clean, and `go test -run Example ./...` passes.
4. `go doc` output for changed packages reads correctly.
5. If files under `.claude/` or `docs/engineering/` changed, `./scripts/check-framework.sh` passes.
6. For anything beyond a small correction, run `/review-change` so an independent reader checks accuracy against the code.

## 5. Hand over

Report the documents changed, what each now says that it did not before, the checks run with results, and any statement left unverified. A human approves the merge.

## Rules

- Do not change application behavior under a documentation task.
- Changes to the engineering system itself (`AGENTS.md`, `CLAUDE.md`, `.claude/`, `docs/engineering/`, `.github/`) alter how every agent behaves. Propose them, get explicit human approval, and keep them in their own pull request.
- No secrets, internal hostnames, credentials, or customer data in documentation or examples.
