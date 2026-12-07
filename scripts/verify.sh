#!/usr/bin/env bash
# Repository verification gate: formatting, static analysis, build, and tests.
#
# Usage: ./scripts/verify.sh
#
# Runs every check, reports each as PASS, FAIL, or SKIP, and exits non-zero if
# any check failed. It changes no files. /verify-change, CONTRIBUTING.md, and
# CI all call this script, so there is one definition of "verified".
#
# Until the module-initialisation phase creates go.mod, the Go checks are
# reported as skipped.

set -uo pipefail
cd "$(dirname "$0")/.."

failed=0
pass() { echo "PASS  $1"; }
fail() { echo "FAIL  $1"; failed=1; }
skip() { echo "SKIP  $1 ($2)"; }

run() {
  local name=$1
  shift
  echo "----  $name: $*"
  if "$@"; then pass "$name"; else fail "$name"; fi
}

if [[ ! -f go.mod ]]; then
  if [[ -n "$(git ls-files -co --exclude-standard -- '*.go' 2>/dev/null | head -n 1)" ]]; then
    echo "----  go module"
    fail "go module: .go files exist but there is no go.mod"
  else
    skip "gofmt, go vet, go build, go test" "no go.mod yet; Go checks start with the module-initialisation phase"
  fi
else
  if ! command -v go >/dev/null 2>&1; then
    fail "go toolchain: go is not installed"
  else
    echo "----  toolchain: $(go version)"

    echo "----  gofmt: gofmt -l ."
    unformatted=$(gofmt -l . 2>&1)
    if [[ -z "$unformatted" ]]; then
      pass "gofmt"
    else
      echo "$unformatted"
      fail "gofmt: the files above need formatting (run: gofmt -w <file>)"
    fi

    run "go mod verify" go mod verify

    # -diff (Go 1.23+) reports what tidy would change without changing it.
    if go mod tidy -diff >/dev/null 2>&1 || [[ $? -eq 1 ]]; then
      run "go mod tidy" go mod tidy -diff
    else
      skip "go mod tidy" "this Go version has no 'go mod tidy -diff'"
    fi

    # go vet and go test fail on a module with no packages, which is the state
    # right after go.mod is created. That is not a defect in the code.
    if [[ -z "$(go list ./... 2>/dev/null | head -n 1)" ]]; then
      skip "go vet, go build, go test" "the module has no packages yet"
    else
      run "go vet" go vet ./...
      run "go build" go build ./...
      run "go test" go test -race -count=1 ./...
    fi

    if command -v staticcheck >/dev/null 2>&1; then
      run "staticcheck" staticcheck ./...
    else
      skip "staticcheck" "not installed"
    fi

    if command -v govulncheck >/dev/null 2>&1; then
      run "govulncheck" govulncheck ./...
    else
      skip "govulncheck" "not installed"
    fi
  fi
fi

echo
if [[ $failed -ne 0 ]]; then
  echo "verify: FAILED"
  exit 1
fi
echo "verify: OK"
