---
name: go-interfaces
description: Go interface design - small consumer-defined interfaces, accept interfaces and return structs, the typed-nil pitfall, fakes for tests, interfaces versus generics. Use when introducing, changing or reviewing an interface.
---

# Interfaces

Interfaces in Go are satisfied implicitly. That lets the code that *uses* a behaviour describe exactly what it needs, without the provider knowing.

## Rules

1. **The consumer defines the interface**, in its own package, listing only the methods it calls.
2. **Keep them small.** One to three methods. The bigger the interface, the weaker the abstraction.
3. **Accept interfaces, return concrete types.** Returning a struct lets you add methods later without breaking anyone.
4. **Do not define an interface until something needs it**: a second implementation, a test seam at an I/O boundary, or a package boundary to invert. An interface with one implementation and no consumer-side reason is noise.
5. **Do not mirror a struct with an interface in the same package.** That is the provider guessing at what consumers want.
6. **Reuse standard interfaces** where they fit: `io.Reader`, `io.Writer`, `fmt.Stringer`, `error`, `sort.Interface`.
7. **Adding a method to an exported interface is a breaking change.** Every implementation outside the package stops compiling.

```go
// In the package that needs users, not the package that stores them.
type UserFinder interface {
	FindUser(ctx context.Context, id string) (User, error)
}
```

## Compile-time check

Where a type must satisfy an interface and nothing else would prove it at build time:

```go
var _ UserFinder = (*PostgresUsers)(nil)
```

## The typed-nil pitfall

An interface value is nil only when both its type and its value are nil. Returning a nil pointer through an interface type produces a non-nil interface.

```go
type ValidationError struct{ Field string }

func (e *ValidationError) Error() string { return "invalid " + e.Field }

// Wrong: the returned error is non-nil even when p is nil.
func checkWrong(ok bool) error {
	var p *ValidationError
	if !ok {
		p = &ValidationError{Field: "name"}
	}
	return p
}

// Right: return an untyped nil explicitly.
func check(ok bool) error {
	if !ok {
		return &ValidationError{Field: "name"}
	}
	return nil
}
```

## Method sets

A method with a pointer receiver is in the method set of `*T` only. If any method needs a pointer receiver, `*T` is what satisfies the interface, and you pass `&value`.

## Optional capabilities

To let implementations offer more without widening the interface, test for a second interface at run time, as `io.Copy` does with `io.WriterTo`:

```go
type Flusher interface{ Flush() error }

func finish(w io.Writer) error {
	if f, ok := w.(Flusher); ok {
		return f.Flush()
	}
	return nil
}
```

Always use the two-value form of a type assertion unless a panic is the intended outcome.

## Testing

Prefer a small hand-written fake to a generated mock. A fake is ordinary code that implements the consumer's interface with in-memory behaviour. It reads clearly, survives refactoring, and needs no extra dependency. Adding a mocking library is a dependency decision and needs approval.

## Interface or type parameter

- Interface: different types, same behaviour, chosen at run time.
- Type parameter: the same algorithm over several types where the caller's concrete type must be preserved (containers, `slices`-style helpers).

If the function body only calls methods on the argument, an interface is enough.

## Checklist

- [ ] Declared in the consuming package.
- [ ] Three methods or fewer, or a recorded reason.
- [ ] Functions return concrete types.
- [ ] No function returns a typed nil through an interface.
- [ ] Tests use fakes of consumer-side interfaces.

## Related skills

`go-struct-composition`, `go-package-architecture`, `go-testing`, `go-error-handling`.
