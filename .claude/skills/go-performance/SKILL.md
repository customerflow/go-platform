---
name: go-performance
description: Go performance work - measuring with benchmarks and pprof, reducing allocations, escape analysis, bounded concurrency, profile-guided optimisation. Use when investigating or improving latency, throughput, CPU or memory use.
---

# Performance

Performance work is an experiment: a stated goal, a baseline, one change, a measurement. Without all four it is guessing.

## Procedure

1. **State the goal in numbers.** "p99 of X under 50 ms at N requests/s", "halve allocations per call in Y". If there is no target, there is no task.
2. **Reproduce and record a baseline** with a benchmark or load test that resembles real input (see `go-testing` for benchmark mechanics). Save the output.
3. **Profile before changing anything.** The bottleneck is rarely where it looks.
4. **Change one thing.** Keep the change as small and readable as the gain allows.
5. **Measure again, the same way**, with enough runs to compare distributions (`-count=10` and `benchstat`).
6. **Keep it only if the gain is real and worth the complexity.** Revert otherwise. Commit the benchmark either way.

## Profiling

```bash
# CPU and memory from a benchmark
go test -run '^$' -bench BenchmarkX -cpuprofile cpu.out -memprofile mem.out ./path/to/pkg
go tool pprof -top cpu.out
go tool pprof -top -sample_index=alloc_space mem.out

# What escapes to the heap, and what gets inlined
go build -gcflags='-m' ./path/to/pkg 2>&1 | grep -E 'escapes|moved to heap'

# Scheduler, GC, and blocking behaviour
go test -run '^$' -bench BenchmarkX -trace trace.out ./path/to/pkg && go tool trace trace.out
```

For a running service, `net/http/pprof` exposes the same profiles plus `block` and `mutex`. It reveals internals: serve it only on a separate, non-public listener, and treat adding it as a security-relevant change.

Do not commit profile output; it is ignored by `.gitignore`.

## Where time usually goes

| Symptom in the profile | Usual cause | Usual fix |
|---|---|---|
| `runtime.mallocgc`, high GC share | Allocation in a hot path | Preallocate (`make([]T, 0, n)`), reuse buffers, avoid `[]byte`/`string` round trips, `strings.Builder` |
| `runtime.growslice`, `mapassign` | Containers growing | Size them up front |
| Syscalls dominate | Unbuffered or chatty I/O | `bufio`, batching, fewer round trips |
| `reflect.*` | Reflection-based encoding in a hot loop | Encode by hand for that type, or cache the reflection work |
| Mutex or channel wait | Contention | Shorter critical sections, sharding, less sharing |
| Many goroutines, little work | Unbounded fan-out | Bound concurrency (see `go-context-concurrency`) |
| Slow queries | N+1 or missing index | Fix the query (see `go-database-architecture`) |

Algorithm and data-structure choices beat every micro-optimisation. Look there first.

## Use with evidence only

- `sync.Pool`: helps only for large, frequently allocated, short-lived objects; adds lifetime hazards.
- Struct field reordering, manual inlining, avoiding `defer`: measurable only in the very hottest loops.
- `GOGC` and `GOMEMLIMIT` tuning: after allocation has been reduced, not instead.
- Profile-guided optimisation: commit a representative CPU profile as `default.pgo` in the main package (Go 1.21+). Refresh it deliberately; it is an input to the build.
- `unsafe`: needs a benchmark showing the gain, a justification in the code, and security review.

## Do not

- Optimise without a profile.
- Trade away correctness, bounds checks, timeouts, or input limits for speed.
- Report a single benchmark run as a result.
- Mix a performance change with a behaviour change in one commit.

## Reporting

Give the goal, the exact commands, the environment (CPU, Go version), and before/after figures with the `benchstat` comparison. State plainly when a change made no significant difference.

## Related skills

`go-testing`, `go-context-concurrency`, `go-refactoring`, `go-database-architecture`.
