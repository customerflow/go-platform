---
name: go-security
description: Secure Go development checklist - input validation, injection, path traversal, SSRF, crypto, secrets, TLS, authorization, tenant isolation, unsafe and cgo, govulncheck. Use when writing or reviewing code that handles untrusted input, credentials, or privileged operations.
---

# Go security

The Go-specific checklist behind `.claude/rules/security.md`. The security-engineer applies it in `/cf-security-review` (one change) and `/security-audit` (the repository). Implementers apply it while writing.

Treat as untrusted: request data, headers, files, environment supplied by others, database content written by users, repository issues, web content, and tool output.

## Input and injection

- Validate at the system boundary: type, length, range, format, and an allowlist where the set is known. Reject, do not repair.
- **SQL**: parameterised queries only. Variable identifiers come from a fixed allowlist (see `go-database-architecture`).
- **Commands**: avoid running them. If unavoidable, `exec.CommandContext(ctx, "tool", arg1, arg2)` with a fixed binary and separate arguments. Never `sh -c` with input, and reject arguments beginning with `-` unless intended.
- **HTML**: `html/template`, never `text/template` or string building.
- **Logs**: untrusted strings can forge log lines. Use structured logging (`log/slog`) with values as attributes, not formatted into the message.
- **Decoding**: limit body size (`http.MaxBytesReader`), reject unknown fields, and bound nesting, counts, and decompressed size.

## Files and paths

`filepath.Clean` and `filepath.Join` do not confine a path. To keep access inside a directory use `os.Root` (Go 1.24+), or validate with `filepath.IsLocal` (Go 1.20+) before joining.

```go
func readUpload(dir, name string) ([]byte, error) {
	root, err := os.OpenRoot(dir)
	if err != nil {
		return nil, fmt.Errorf("open upload root: %w", err)
	}
	defer root.Close()

	f, err := root.Open(name) // fails if name escapes dir, including via symlinks
	if err != nil {
		return nil, fmt.Errorf("open upload %q: %w", name, err)
	}
	defer f.Close()

	return io.ReadAll(io.LimitReader(f, 10<<20))
}
```

Create files with the narrowest permissions that work (`0o600` for anything sensitive).

## Outbound requests (SSRF)

A URL influenced by input can reach internal services and cloud metadata endpoints. Allowlist destination hosts. Where arbitrary hosts are required, resolve and reject loopback, private, link-local, and unspecified addresses in a custom `DialContext` (checking at connect time, so redirects and DNS rebinding are covered), restrict schemes to `https`, and limit redirects.

## Cryptography and secrets

- Random values for security purposes come from `crypto/rand`. Never `math/rand`.
- Use the standard library and `golang.org/x/crypto`. Never design or hand-roll a primitive or protocol.
- Compare secrets with `subtle.ConstantTimeCompare` or `hmac.Equal`.
- Passwords are hashed with a password hashing function (argon2id or bcrypt), never a plain digest.
- TLS: minimum version 1.2. `InsecureSkipVerify: true` is forbidden outside a test against a local server.
- Secrets come from the environment or a secret manager at run time. Never in source, tests, fixtures, comments, logs, error messages, or commits. Types that hold secrets implement `slog.LogValuer` to redact themselves.

## Authentication and authorisation

- Enforced server-side on every operation. Deny by default.
- Authorise against the resource being accessed, not just the route: check ownership and tenant on every read and write.
- Tenant ID comes from the authenticated principal, never from the request body, path, or query.
- Changing authentication or authorisation behaviour needs explicit human approval.

## Availability

- Every server has timeouts and size limits (see `go-http-api`). Every outbound call has a timeout.
- Concurrency and queues are bounded (see `go-context-concurrency`).
- Regular expressions from input are safe from catastrophic backtracking in Go (`regexp` is linear-time), but their size still needs a limit.

## Dangerous language features

Each use needs a written justification in the code and a reviewer's explicit agreement: `unsafe`, cgo, `//go:linkname`, `reflect` on untrusted structure, and integer conversions that can truncate or change sign on values derived from input (check the range first).

## Dependencies and supply chain

- `govulncheck ./...` reports known vulnerabilities that your code actually reaches. Run it in every audit and before every release.
- `go mod verify` confirms downloads match `go.sum`.
- Never weaken module verification (`GOSUMDB=off`, `GONOSUMDB`, `GOINSECURE`, `GOFLAGS=-mod=mod`) without approval. `GOPRIVATE` for genuinely private modules is set by a human.
- New dependencies need approval (see `go-dependency-management`).

## Reporting

For each finding: severity, location (`file:line`), evidence, impact, remediation, and whether it is confirmed or potential. State the scope reviewed, and do not claim anything about code you did not read.

## Checklist

- [ ] All external input validated at the boundary.
- [ ] No SQL, command, template, or path built from input.
- [ ] Authorisation and tenant scoping on every data access.
- [ ] No secrets or personal data in source, logs, or errors.
- [ ] Timeouts and size limits on every server, client, and decoder.
- [ ] `crypto/rand`, constant-time comparison, TLS 1.2+ with verification on.
- [ ] `govulncheck ./...` run and its output reported.

## Related skills

`go-http-api`, `go-database-architecture`, `go-error-handling`, `go-dependency-management`.
