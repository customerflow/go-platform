#!/usr/bin/env bash
# Validates the agentic engineering system in this repository.
#
# Usage: ./scripts/check-framework.sh
#
#   1. structure   agents, skills, rules, settings, and documents are present,
#                  well formed, and consistent (scripts/check_framework.py)
#   2. syntax      shell scripts and Python files parse
#   3. guard       the approval and safety hook behaves as specified
#                  (scripts/test_hooks.py)
#   4. secrets     no tracked or untracked-but-unignored file contains a secret
#
# It changes no files. Run it after any change under .claude/, .github/,
# scripts/, or docs/engineering/. CI runs it on every pull request.

set -euo pipefail
cd "$(dirname "$0")/.."

for tool in python3 git; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "MISSING TOOL: $tool" >&2
    exit 1
  fi
done

echo "==> Structure"
python3 -I scripts/check_framework.py

echo "==> Syntax"
bash -n scripts/verify.sh
bash -n scripts/check-framework.sh
sh -n .claude/hooks/run-guard.sh
python3 -I - <<'PY'
import ast
for path in (".claude/hooks/guard.py", "scripts/check_framework.py", "scripts/test_hooks.py"):
    with open(path, encoding="utf-8") as handle:
        ast.parse(handle.read(), filename=path)
print("Shell and Python syntax: OK")
PY

echo "==> Guard hook"
python3 -I scripts/test_hooks.py

echo "==> Secrets"
# Tracked files plus untracked files that are not ignored.
git ls-files -co --exclude-standard -z | xargs -0 -r python3 -I .claude/hooks/guard.py scan

echo
echo "Framework check: OK"
echo "Note: This check does not validate compatibility with your installed Claude Code version."
