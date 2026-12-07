---
name: go-struct-composition
description: Struct design and composition in Go - embedding versus named fields, method promotion, decorators, dependency injection through fields, zero values, copy safety. Use when designing or reviewing struct types.
---

# Struct composition

Go has no inheritance. Behaviour is assembled by holding other values (composition) and, where it helps, promoting their methods (embedding).

## Embedding versus a named field

| Use | When |
|---|---|
| Named field | The default. The outer type *has* the inner one and decides what to expose. |
| Embedding | The outer type should be usable *as* the inner one, and every promoted method is one you want in your API. |

Embedding is not inheritance. A promoted method runs with the *inner* value as its receiver. It cannot call an "overridden" method on the outer type.

Embedding in an exported struct publishes the embedded type's entire method set as your API, forever. The classic mistake:

```go
// Wrong: Lock and Unlock become part of Cache's public API.
type Cache struct {
	sync.Mutex
	items map[string]string
}

// Right: the mutex is an implementation detail. Say what it guards.
type SafeCache struct {
	mu    sync.Mutex // guards items
	items map[string]string
}
```

## Dependencies are fields

A struct states what it needs as fields of small interface types, supplied by a constructor. No globals, no service locator.

```go
type Notifier interface {
	Notify(ctx context.Context, userID, msg string) error
}

type Service struct {
	notifier Notifier
	now      func() time.Time
}

func NewService(n Notifier, now func() time.Time) *Service {
	return &Service{notifier: n, now: now}
}
```

## Decorators by wrapping

Add behaviour around an interface by holding it and implementing the same interface. Embed the interface when you want to override only some methods and pass the rest through.

```go
type Store interface {
	Get(ctx context.Context, key string) (string, error)
	Put(ctx context.Context, key, value string) error
}

// loggingStore logs writes and passes reads straight through.
type loggingStore struct {
	Store
	log *slog.Logger
}

func (s loggingStore) Put(ctx context.Context, key, value string) error {
	s.log.InfoContext(ctx, "put", "key", key)
	return s.Store.Put(ctx, key, value)
}
```

An embedded interface that is nil panics on the first promoted call. Construct such types only through a function that sets it.

## Struct design rules

- **Zero value.** Make it usable where practical, or make construction through `New...` the only documented path.
- **Copy safety.** A struct holding a `sync` type, or one that owns a slice/map it mutates, must not be copied. Use pointer receivers and pass pointers. `go vet` (copylocks) catches some cases.
- **Value or pointer.** Small immutable data (a `Money`, a `Point`) is a value. Anything with identity or mutable state is a pointer. Be consistent per type.
- **Keep fields unexported** unless the struct is plain data. Exported fields cannot be validated or changed later.
- **Group fields** by purpose, and put a mutex directly above the fields it guards.
- **Compose interfaces from interfaces**, as `io.ReadWriter` does, instead of writing a large one.
- **Config structs** suit many required settings; functional options suit optional ones (see `go-functional-programming`).

## Checklist

- [ ] Every embedding is deliberate: all promoted methods belong in the API.
- [ ] No embedded `sync.Mutex` or other lock in an exported type.
- [ ] Dependencies arrive through the constructor as interface-typed fields.
- [ ] Types that must not be copied use pointer receivers throughout.
- [ ] The zero value is either useful or unreachable through the documented API.

## Related skills

`go-interfaces`, `go-functional-programming`, `go-idioms`, `go-context-concurrency`.
