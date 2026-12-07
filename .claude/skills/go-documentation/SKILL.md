---
name: go-documentation
description: Go documentation - doc comments, package comments and doc.go, runnable examples, deprecation notices, README and changelog upkeep, ADRs. Use when writing or reviewing documentation for Go code or this repository.
---

# Documentation

Documentation ships in the same change as the code it describes. A change that alters an interface or operational behaviour and leaves the docs untouched is incomplete.

## Doc comments

Every exported identifier has one. So does every package.

- Start with the identifier's name and write complete sentences: `// Parse reads a duration in ISO 8601 form.`
- Describe the contract, not the implementation: what it does, what it returns, when it fails and with which errors, whether it is safe for concurrent use, who owns returned slices and maps, what the zero value means.
- Do not restate the signature.
- Link other identifiers with brackets: `[Client.Do]`, `[context.Context]`, `[errors.Is]`.
- Lists, headings (`# Heading`), and indented code blocks are rendered; `gofmt` normalises their layout.

```go
// ErrExpired is returned by [Verify] when the token is past its expiry time.
var ErrExpired = errors.New("token expired")

// Verify checks the signature and expiry of token against key.
//
// It returns [ErrExpired] if the token is well formed but no longer valid,
// and a wrapped parsing error if it is malformed. Verify is safe for
// concurrent use.
func Verify(token string, key []byte) (Claims, error) {
	return verify(token, key, time.Now)
}
```

### Package comments

One per package, in `doc.go` when it is more than a sentence. It begins `// Package name ...` and tells a newcomer what the package is for and where to start.

### Deprecation

Add a paragraph that starts with `Deprecated:` and names the replacement. Tools surface it. Keep the deprecated identifier working until a major version removes it.

```go
// Sum returns the hex digest of data.
//
// Deprecated: Use [Digest], which returns the raw bytes.
func Sum(data []byte) string { return hex.EncodeToString(Digest(data)) }
```

## Runnable examples

An example is documentation the compiler and `go test` keep honest. Put them in `example_test.go` in the external test package.

```go
func ExampleSlug() {
	fmt.Println(Slug("Hello World"))
	// Output: hello-world
}
```

Naming: `Example` (package), `ExampleF` (function), `ExampleT` (type), `ExampleT_M` (method), with a `_suffix` for variants. Without an `// Output:` comment an example is compiled but not run.

Larger, runnable programs that show the platform in use belong in `examples/`.

## Repository documents

| Document | Holds | Update when |
|---|---|---|
| `README.md` | What this is, how to set up and run checks | Setup, commands, or scope change |
| `docs/adr/` | Architecture decisions and their reasons | A durable design decision is made (`/design-architecture`) |
| `docs/plans/` | Approved implementation plans | `/plan-feature` |
| `docs/engineering/` | How the agent team works | The engineering system changes |
| `CHANGELOG.md` | User-visible changes per release | Every user-visible change (`/prepare-release` checks it) |

Write for the reader who was not in the conversation: full sentences, defined terms, concrete commands. Do not document what the code will make false next week; link to the source of truth instead.

## Checking

```bash
go doc ./path/to/pkg            # package overview as a reader sees it
go doc -all ./path/to/pkg       # every exported identifier with its comment
go vet ./...                    # flags malformed examples, among other things
go test -run Example ./...      # runs every example with an Output comment
```

## Roles

The frontend-engineer owns consumer-facing documentation: package docs, examples, API reference. The product-manager owns product-facing documentation. The architect owns ADRs. Whoever changes behaviour updates the doc comments on what they touched.

## Checklist

- [ ] Every new or changed exported identifier has an accurate doc comment.
- [ ] The package comment still describes the package.
- [ ] Error conditions and concurrency safety are stated.
- [ ] New public behaviour has a runnable example.
- [ ] README, changelog, and ADRs are updated where the change affects them.
- [ ] `go doc` output reads well and `go test -run Example ./...` passes.

## Related skills

`go-idioms`, `go-testing`, `go-release-management`, `go-module-design`.
