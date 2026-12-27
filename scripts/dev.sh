#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
SESSION="enghub"

cd "$REPO_ROOT"

echo "==> [1/5] git status"
git status

echo "==> [2/5] git pull"
git pull

if ! command -v tmux >/dev/null 2>&1; then
  echo "Error: tmux is not installed or not in PATH." >&2
  exit 1
fi

if ! command -v agy >/dev/null 2>&1; then
  echo "Error: agy is not installed or not in PATH." >&2
  exit 1
fi

if tmux has-session -t "$SESSION" 2>/dev/null; then
  echo "==> [3-4/5] tmux session '$SESSION' already exists; skipping creation"
else
  echo "==> [3/5] starting dev server in tmux ($SESSION:server)"
  tmux new-session -d -s "$SESSION" -n server -c "$REPO_ROOT"
  tmux send-keys -t "$SESSION:server" "npm run dev" C-m

  echo "==> [4/5] starting agy in tmux ($SESSION:agy)"
  tmux new-window -t "$SESSION" -n agy -c "$REPO_ROOT"
  tmux send-keys -t "$SESSION:agy" "agy" C-m
fi

echo "==> [5/5] opening Zed"
if command -v zed >/dev/null 2>&1; then
  zed .
elif command -v zeditor >/dev/null 2>&1; then
  zeditor .
else
  echo "Warning: neither 'zed' nor 'zeditor' found in PATH." >&2
fi

if [ -n "${TMUX:-}" ]; then
  tmux switch-client -t "$SESSION:agy"
else
  tmux attach-session -t "$SESSION:agy"
fi
