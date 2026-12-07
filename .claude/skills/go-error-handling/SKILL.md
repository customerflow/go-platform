---
name: go-error-handling
description: Go error handling - wrapping with %w, sentinel and typed errors, errors.Is and errors.As, translating errors at boundaries, panic and recover policy. Use when writing or reviewing code that returns or handles errors.
---

# Error handling

Errors are ordinary values. Every error is either handled or returned, exactly once.

## Rules

1. **Never ignore an error.** If discarding one is truly correct, write `_ =` and a comment saying why.
2. **Handle once.** Log an error or return it, not both. Logging at every level produces the same failure five times.
3. **Add context when returning.** Say what this function was doing, with the identifying values:

   ```go
   func loadUser(ctx context.Context, db *sql.DB, id string) (User, error) {
   	var u User
   	err := db.QueryRowContext(ctx, `SELECT id, name FROM users WHERE id = $1`, id).Scan(&u.ID, &u.Name)
   	if err != nil {
   		return User{}, fmt.Errorf("load user %q: %w", id, err)
   	}
   	return u, nil
   }
   ```

4. **Message style.** Lowercase, no trailing punctuation, no "failed to" or "error:" prefix. Messages are joined with `: ` up the stack and should read as one sentence.
5. **`%w` is an API decision.** Wrapping with `%w` lets callers match the inner error, which makes it part of your contract. Use `%v` when the cause is an implementation detail callers must not depend on.
6. **Match with `errors.Is` and `errors.As`.** Never `==` on an error that may be wrapped, and never match on message text.
7. **Do not panic for expected failures.** `panic` is for programmer errors and impossible states. Library code returns errors.
8. **Recover only at a boundary**: the top of a goroutine or a request handler, to convert a panic into a logged error and keep the process alive. Never use `recover` as control flow.

## Kinds of error

| Kind | Use when | Caller checks with |
|---|---|---|
| Sentinel: `var ErrNotFound = errors.New("not found")` | A fixed condition callers branch on | `errors.Is` |
| Typed: a struct implementing `error` | The caller needs data from the error | `errors.As` |
| Opaque: `fmt.Errorf("...: %v", err)` | Nothing the caller can act on | not at all |

```go
var ErrNotFound = errors.New("not found")

// ValidationError reports which field was rejected and why.
type ValidationError struct {
	Field  string
	Reason string
}

func (e *ValidationError) Error() string {
	return fmt.Sprintf("invalid %s: %s", e.Field, e.Reason)
}
```

Pick pointer or value receiver for an error type and use it consistently; `errors.As` targets must match.

## Translate at boundaries

Each layer speaks its own error vocabulary. Storage errors become domain errors; domain errors become transport responses, in one place.

```go
func findUser(ctx context.Context, db *sql.DB, id string) (User, error) {
	u, err := loadUser(ctx, db, id)
	if errors.Is(err, sql.ErrNoRows) {
		return User{}, fmt.Errorf("user %q: %w", id, ErrNotFound)
	}
	return u, err
}
```

Never send an internal error string to a client. Map known domain errors to a response and log the rest with a correlation ID (see `go-http-api`).

## Several errors

- `errors.Join(errs...)` (Go 1.20+) combines independent failures; `errors.Is` and `errors.As` see through it.
- For concurrent work, `errgroup` returns the first error and cancels the rest (see `go-context-concurrency`).

## Errors from deferred cleanup

A failed `Close` on something you wrote to is a real failure. Capture it without hiding an earlier error:

```go
func writeFile(path string, data []byte) (err error) {
	f, err := os.Create(path)
	if err != nil {
		return fmt.Errorf("create %s: %w", path, err)
	}
	defer func() {
		if cerr := f.Close(); cerr != nil && err == nil {
			err = fmt.Errorf("close %s: %w", path, cerr)
		}
	}()
	if _, err := f.Write(data); err != nil {
		return fmt.Errorf("write %s: %w", path, err)
	}
	return nil
}
```

## Checklist

- [ ] No discarded errors without a comment.
- [ ] Each returned error carries context from this function.
- [ ] `%w` only where callers are meant to match the cause.
- [ ] No `==` or string comparison on errors.
- [ ] No secrets, tokens, or personal data in error messages.
- [ ] Tests cover the error paths, asserting with `errors.Is` / `errors.As`.

## Related skills

`go-idioms`, `go-context-concurrency`, `go-http-api`, `go-security`.
