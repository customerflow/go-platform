---
name: go-functional-programming
description: Functional techniques in Go - pure functions, closures, higher-order functions, functional options, middleware composition, generics and iterators. Use when designing APIs or logic that benefit from functions as values.
---

# Functional programming in Go

Go is not a functional language, but functions are first-class values and that is enough for a useful, idiomatic subset. Use these techniques where they make code easier to test and compose. Do not import a functional style wholesale.

## Use

### Pure core, imperative shell

Put decisions in functions that take values and return values, with no I/O, clock, randomness, or shared state. Keep I/O at the edges. Pure functions need no fakes to test.

Inject non-determinism as a function value rather than calling it directly:

```go
type Clock func() time.Time

// Expired reports whether a token issued at issued has outlived ttl.
func Expired(now Clock, issued time.Time, ttl time.Duration) bool {
	return now().Sub(issued) > ttl
}
```

### Functional options

For constructors with optional configuration. They keep the zero-configuration call short and let the API grow without breaking callers.

```go
type Server struct {
	addr    string
	timeout time.Duration
}

type Option func(*Server)

func WithTimeout(d time.Duration) Option {
	return func(s *Server) { s.timeout = d }
}

func NewServer(addr string, opts ...Option) *Server {
	s := &Server{addr: addr, timeout: 30 * time.Second}
	for _, opt := range opts {
		opt(s)
	}
	return s
}
```

If an option can fail, make the type `func(*Server) error` and return the first error from the constructor. If every caller sets most options, a plain config struct is simpler.

### Decorators and middleware

A function that takes a behaviour and returns the same shape with something added. This is how cross-cutting concerns compose without inheritance.

```go
type Middleware func(http.Handler) http.Handler

// Chain applies middleware so that the first one listed runs outermost.
func Chain(h http.Handler, mw ...Middleware) http.Handler {
	for i := len(mw) - 1; i >= 0; i-- {
		h = mw[i](h)
	}
	return h
}
```

### Function types that satisfy interfaces

A one-method interface can have a function adapter, as `http.HandlerFunc` does. It lets callers pass a closure where an interface is expected.

```go
type Validator interface {
	Validate(input string) error
}

type ValidatorFunc func(string) error

func (f ValidatorFunc) Validate(input string) error { return f(input) }
```

### Generic helpers and iterators

Use the standard `slices` and `maps` packages before writing your own helper. Write a generic function when the same loop has appeared for several types. Range-over-function iterators (`iter.Seq`, Go 1.23+) let a type expose a sequence without allocating a slice.

```go
// Filter yields the elements of seq for which keep returns true.
func Filter[T any](seq iter.Seq[T], keep func(T) bool) iter.Seq[T] {
	return func(yield func(T) bool) {
		for v := range seq {
			if keep(v) && !yield(v) {
				return
			}
		}
	}
}
```

### Immutability by convention

Go cannot enforce it, so design for it: pass small structs by value, return copies (`slices.Clone`, `maps.Clone`), and write "with" methods that return a modified copy instead of mutating.

## Avoid

- Map/filter/reduce chains where a `for` loop is clearer. A loop is idiomatic Go.
- Hand-rolled `Option`, `Result`, or `Either` types. Go uses `(T, error)` and `(T, bool)`.
- Currying and point-free composition helpers.
- Closures that capture and mutate shared state across goroutines without synchronisation.
- Generic abstractions with a single instantiation.

## Checklist

- [ ] Domain decisions are pure functions with table-driven tests.
- [ ] Time, randomness, and ID generation are injected.
- [ ] Options or a config struct, not a growing positional parameter list.
- [ ] No functional helper duplicates something in `slices`, `maps`, or `iter`.

## Related skills

`go-interfaces`, `go-struct-composition`, `go-testing`, `go-http-api`.
