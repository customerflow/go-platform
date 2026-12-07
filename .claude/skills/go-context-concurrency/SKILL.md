---
name: go-context-concurrency
description: context.Context and concurrency in Go - cancellation, deadlines, goroutine lifetimes, channels, mutexes, errgroup, graceful shutdown, data races. Use when code starts goroutines, shares state, or does blocking I/O.
---

# Context and concurrency

## Context

- `ctx context.Context` is the first parameter of every function that blocks, does I/O, or calls one that does.
- Never store a context in a struct. Never pass nil; use `context.TODO()` while plumbing is incomplete.
- Derive, do not replace: `ctx, cancel := context.WithTimeout(ctx, d)` and `defer cancel()` on the next line. A missing `cancel` leaks a timer.
- Set deadlines at boundaries (incoming request, outgoing call). Inner code inherits them.
- Pass `ctx` to every blocking call: `QueryContext`, `http.NewRequestWithContext`, `exec.CommandContext`.
- Context values are for request-scoped metadata that crosses API boundaries (request ID, authenticated principal), never for optional parameters or dependencies. Use an unexported key type.
- On cancellation return `ctx.Err()`, wrapped with context, promptly.

```go
type ctxKey int

const requestIDKey ctxKey = iota

func WithRequestID(ctx context.Context, id string) context.Context {
	return context.WithValue(ctx, requestIDKey, id)
}

func RequestID(ctx context.Context) (string, bool) {
	id, ok := ctx.Value(requestIDKey).(string)
	return id, ok
}
```

## Goroutines

**Never start a goroutine without knowing how it stops and who waits for it.**

- Every goroutine has an owner that can cancel it (context) and waits for it (`WaitGroup`, `errgroup`, or a done channel).
- Library functions are synchronous by default. Let the caller decide to run them concurrently.
- Bound concurrency. Unbounded `go` in a loop over input is a resource-exhaustion bug.
- Recover panics at the top of long-lived goroutines; an unrecovered panic kills the process.

```go
// fetchAll fetches every URL with at most limit requests in flight.
// The first failure cancels the rest.
func fetchAll(ctx context.Context, urls []string, limit int, fetch func(context.Context, string) error) error {
	g, ctx := errgroup.WithContext(ctx)
	g.SetLimit(limit)
	for _, u := range urls {
		g.Go(func() error {
			return fetch(ctx, u)
		})
	}
	return g.Wait()
}
```

`errgroup` is `golang.org/x/sync/errgroup`, a dependency that needs approval before first use. Before Go 1.22, loop variables were shared across iterations and had to be copied before capture; check the `go` directive.

## Sharing state

- **Mutex** to protect state. **Channel** to hand off ownership or signal events. Do not use a channel as a lock.
- Keep critical sections short. Never hold a lock across I/O or a callback.
- Document what each mutex guards. Never copy a struct that contains one (see `go-struct-composition`).
- `sync/atomic` typed values for single counters and flags. `sync.Once` / `sync.OnceValue` for one-time initialisation.
- `sync.RWMutex` only when profiling shows read contention.

## Channels

- The sender closes; the receiver never does. Close only to tell receivers no more values are coming.
- Every send and receive that can block also selects on `ctx.Done()`, or it can leak a goroutine forever.
- Unbuffered by default. A buffer size is a design decision; write down why it is that number.
- A `select` with a `default` case inside a loop is a busy-wait unless something else blocks.

```go
func send(ctx context.Context, out chan<- int, v int) error {
	select {
	case out <- v:
		return nil
	case <-ctx.Done():
		return ctx.Err()
	}
}
```

## Graceful shutdown

Catch the signal with `signal.NotifyContext`, stop accepting work, give in-flight work a bounded time to finish, then release resources in reverse order of acquisition. `http.Server.Shutdown` takes its own context with a timeout; do not pass the already-cancelled one.

## Verifying

- `go test -race ./...` on every change that touches concurrent code. `./scripts/verify.sh` always runs with `-race`.
- Do not test with `time.Sleep`. Synchronise on channels or inject a clock. `testing/synctest` (Go 1.25+) gives deterministic virtual time.
- A test that passes only sometimes has found a real bug. Do not retry it into passing.

## Checklist

- [ ] `ctx` first, passed to every blocking call, never stored.
- [ ] Every `WithCancel`/`WithTimeout` has a `defer cancel()`.
- [ ] Every goroutine has an owner, a stop signal, and a waiter.
- [ ] Concurrency is bounded.
- [ ] No blocking channel operation without a `ctx.Done()` case.
- [ ] Race detector is clean.

## Related skills

`go-error-handling`, `go-struct-composition`, `go-testing`, `go-performance`.
