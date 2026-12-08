#!/bin/bash

# PostToolUse hook: formats files Claude edits under client/ with Prettier.
# Never blocks the tool: any failure is reported on stderr and exits 0.

INPUT=$(cat)
FILE_PATH=$(printf '%s' "$INPUT" | node -e '
let s = ""
process.stdin.on("data", (c) => (s += c)).on("end", () => {
  try { process.stdout.write(JSON.parse(s).tool_input?.file_path ?? "") } catch {}
})')

[ -z "$FILE_PATH" ] && exit 0

CLIENT_DIR="${CLAUDE_PROJECT_DIR:-$(pwd)}/client"
case "$FILE_PATH" in
  "$CLIENT_DIR"/*) ;;
  *) exit 0 ;;
esac

PRETTIER="$CLIENT_DIR/node_modules/.bin/prettier"
if [ ! -x "$PRETTIER" ]; then
  echo "prettier not installed; run 'npm install' in client/" >&2
  exit 0
fi

cd "$CLIENT_DIR" && "$PRETTIER" --write --ignore-unknown --log-level warn "$FILE_PATH" >&2
exit 0
