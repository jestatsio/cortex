#!/bin/sh
# cortex claude setup -- points Claude Code at Cortex.
# Usage:  curl -fsSL https://cortex.jestats.io/claude.sh | sh
# The API key comes from $CORTEX_API_KEY if set, otherwise you are prompted.
# Writes the env block of ~/.claude/settings.json; nothing else is touched.
set -eu

KEY="${CORTEX_API_KEY:-}"
if [ -z "$KEY" ]; then
    printf 'Paste your Cortex API key: ' > /dev/tty
    IFS= read -r KEY < /dev/tty
fi
if [ -z "$KEY" ]; then
    echo "No key given, nothing changed." >&2
    exit 1
fi

DIR="$HOME/.claude"
mkdir -p "$DIR"
STAMP=$(date +%Y%m%d-%H%M%S)

CORTEX_API_KEY_VALUE="$KEY" python3 - "$DIR/settings.json" "$STAMP" <<'PY'
import json, os, shutil, sys

path, stamp = sys.argv[1], sys.argv[2]
key = os.environ["CORTEX_API_KEY_VALUE"]

try:
    with open(path) as f:
        settings = json.load(f)
except (FileNotFoundError, json.JSONDecodeError):
    settings = {}

if os.path.exists(path):
    shutil.copy2(path, f"{path}.bak-{stamp}")

env = settings.setdefault("env", {})
env["ANTHROPIC_BASE_URL"] = "https://cortex.jestats.io"
env["ANTHROPIC_AUTH_TOKEN"] = key
env["ANTHROPIC_MODEL"] = "Inkling-2-Mini-oQ4e-mtp"

with open(path, "w") as f:
    json.dump(settings, f, indent=2)
    f.write("\n")

print("Claude Code now points at Cortex, default model Inkling 2 Mini.")
print("Backup of anything replaced sits next to the original (.bak-*).")
print("Run: claude")
PY
