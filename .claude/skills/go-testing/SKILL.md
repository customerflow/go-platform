---
name: go-testing
description: Go testing and benchmarking - table-driven tests, subtests, fakes, golden files, fuzzing, race detector, coverage, benchmarks and benchstat. Use when writing, reviewing or running Go tests and benchmarks.
---

# Testing and benchmarking

Standard library `testing` first. An assertion, comparison, or mocking library is a dependency and needs approval.

## What a good test here looks like

- **Derived from acceptance criteria and changed behaviour**, not from the implementation.
- **Table-driven with subtests** when there are several cases of the same shape.
- **Deterministic.** No `time.Sleep`, no real clock, no network, no dependence on map order or test order. Inject the clock and other non-determinism.
- **Isolated.** `t.TempDir()`, `t.Setenv()`, `t.Cleanup()`; no shared mutable fixtures.
- **Tests behaviour through the public API.** Use the external test package (`package foo_test`) by default; an internal test only when an unexported detail truly needs it.
- **Failure messages say what was expected**: `got X, want Y`, with the input.

```go
func TestSlug(t *testing.T) {
	t.Parallel()

	tests := []struct {
		name string
		in   string
		want string
	}{
		{name: "lowercases", in: "Hello", want: "hello"},
		{name: "replaces spaces", in: "a b", want: "a-b"},
		{name: "empty", in: "", want: ""},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			t.Parallel()
			if got := Slug(tt.in); got != tt.want {
				t.Errorf("Slug(%q) = %q, want %q", tt.in, got, tt.want)
			}
		})
	}
}
```

- `t.Helper()` in every helper so failures point at the caller.
- `t.Fatal` when continuing is meaningless; `t.Error` otherwise, so one run reports every failure.
- `t.Parallel()` only when the code under test shares no state.
- Assert errors with `errors.Is` / `errors.As`, not message text.

## Test doubles

Hand-written fakes of small consumer-side interfaces (see `go-interfaces`). Fake the boundary (clock, storage, HTTP), not your own domain logic.

## Other kinds of test

| Kind | Use for | How |
|---|---|---|
| Example | Documentation that cannot go stale | `func ExampleSlug()` with an `// Output:` comment |
| Golden file | Large or structured output | Files in `testdata/`, regenerated behind an `-update` flag and reviewed in the diff |
| Fuzz | Parsers, decoders, anything taking untrusted bytes | `func FuzzParse(f *testing.F)`; commit the crashers Go writes to `testdata/fuzz` |
| Integration | Real database, real HTTP wiring | Build tag or `testing.Short()` skip; disposable resources only |

## Commands

```bash
./scripts/verify.sh                       # gofmt, vet, build, test -race: the repository gate
go test ./path/to/pkg -run 'TestName/sub' # narrowest relevant test first
go test -race -count=1 ./...              # full suite, no cache
go test -coverprofile=cover.out ./... && go tool cover -func=cover.out
go test -fuzz=FuzzParse -fuzztime=30s ./path/to/pkg
```

Coverage shows what was not run; it does not show that what ran was checked. Do not chase a number.

## Benchmarks

Benchmark only with a question to answer (see `go-performance`).

```go
func BenchmarkSlug(b *testing.B) {
	b.ReportAllocs()
	in := strings.Repeat("Hello World ", 16)
	for b.Loop() {
		Slug(in)
	}
}
```

- `b.Loop()` needs Go 1.24+. On older versions use `for i := 0; i < b.N; i++`, call `b.ResetTimer()` after setup, and assign results to a package-level variable so the compiler cannot remove the call.
- Use `b.Run` sub-benchmarks for input sizes.
- One run is noise. Compare distributions:

```bash
go test -run '^$' -bench 'BenchmarkSlug' -benchmem -count=10 ./path/to/pkg > new.txt
benchstat old.txt new.txt   # golang.org/x/perf/cmd/benchstat; installing it needs approval
```

## Roles

- The implementation owner (backend-engineer or frontend-engineer) writes tests with the code.
- The qa-engineer is read-only: it derives cases from acceptance criteria, runs the suite, and *specifies* missing tests for the owner to write.
- Nobody deletes, skips, or weakens a test to get a pass. A flaky test is a defect to diagnose.

## Reporting

For every check give the exact command, the result (PASS, FAIL, BLOCKED, NOT RUN), and the evidence. Never report a test as passed unless you ran it and saw it pass.

## Checklist

- [ ] Each acceptance criterion has a test; each bug fix has a regression test that failed first.
- [ ] Error paths, boundaries, and (where relevant) authorisation failures are covered.
- [ ] No sleeps, real time, or network.
- [ ] `go test -race ./...` passes with `-count=1`.
- [ ] Skipped and unrun checks are listed with the reason.

## Related skills

`go-interfaces`, `go-context-concurrency`, `go-performance`, `go-code-review`.
