# Testing rules

- Derive tests from acceptance criteria and changed behavior.
- Include negative and authorization cases where relevant.
- Prefer deterministic tests with isolated data. No sleeps, real clocks, or real network in unit tests.
- Run Go tests with the race detector: `go test -race`. `./scripts/verify.sh` is the repository gate.
- Do not delete or weaken tests to obtain a passing result.
- Report exact commands and observed results.
- Clearly label unrun, blocked, flaky, and skipped checks.

See the `go-testing` skill for how to write and run Go tests and benchmarks.
