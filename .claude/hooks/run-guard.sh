#!/bin/sh
# Runs .claude/hooks/guard.py for a PreToolUse hook and fails closed.
#
# Usage: run-guard.sh bash|files      (hook input arrives on stdin)
#
# Exit status 2 tells Claude Code to block the tool call. A missing
# interpreter or guard must block, not silently allow.

dir=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd) || {
  echo "run-guard.sh: cannot locate the hooks directory; tool call blocked" >&2
  exit 2
}

if ! command -v python3 >/dev/null 2>&1; then
  echo "run-guard.sh: python3 is required by the repository guard hook; tool call blocked. Install python3." >&2
  exit 2
fi

if [ ! -f "$dir/guard.py" ]; then
  echo "run-guard.sh: $dir/guard.py is missing; tool call blocked" >&2
  exit 2
fi

# -I: isolated mode. Ignore PYTHON* environment variables and the user site
# directory, so the guard cannot be redirected by the environment it guards.
exec python3 -I "$dir/guard.py" "$@"
