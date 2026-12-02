#!/bin/sh
# cortex opencode setup -- adds the Cortex provider to OpenCode.
# Usage:  curl -fsSL https://cortex.jestats.io/opencode.sh | sh
# The API key comes from $CORTEX_API_KEY if set, otherwise you are prompted.
# The key itself is stored in ~/.zshrc as CORTEX_API_KEY; the OpenCode
# config only references it as {env:CORTEX_API_KEY}.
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

DIR="$HOME/.config/opencode"
mkdir -p "$DIR"
CFG="$DIR/opencode.json"
STAMP=$(date +%Y%m%d-%H%M%S)
if [ -f "$CFG" ]; then
    cp "$CFG" "$CFG.bak-$STAMP"
fi

python3 - "$CFG" <<'PYEOF'
import json, os, sys

path = sys.argv[1]
cfg = {}
if os.path.exists(path):
    with open(path) as f:
        cfg = json.load(f)

cfg.setdefault("$schema", "https://opencode.ai/config.json")
providers = cfg.setdefault("provider", {})
providers["cortex"] = {
    "npm": "@ai-sdk/openai-compatible",
    "name": "Cortex",
    "options": {
        "baseURL": "https://cortex.jestats.io/v1",
        "apiKey": "{env:CORTEX_API_KEY}",
    },
    "models": {
        "Inkling-2-Mini-oQ4e-mtp": {"name": "Inkling 2 Mini"},
        "qwen3.8-27b": {"name": "Qwen 3.8 27B"},
    },
}
had_default = "model" in cfg
if not had_default:
    cfg["model"] = "cortex/Inkling-2-Mini-oQ4e-mtp"

with open(path, "w") as f:
    json.dump(cfg, f, indent=2)
    f.write("\n")

print("Added the Cortex provider to ~/.config/opencode/opencode.json")
if had_default:
    print("Left your existing default model alone.")
    print('To switch by hand, set "model": "cortex/Inkling-2-Mini-oQ4e-mtp"')
    print("in ~/.config/opencode/opencode.json")
else:
    print("Set Cortex Inkling 2 Mini as the default model.")
PYEOF

ZRC="$HOME/.zshrc"
touch "$ZRC"
if grep -q '^export CORTEX_API_KEY=' "$ZRC"; then
    echo "CORTEX_API_KEY is already in ~/.zshrc (left as-is)."
else
    printf '\nexport CORTEX_API_KEY=%s\n' "$KEY" >> "$ZRC"
    echo "Added CORTEX_API_KEY to ~/.zshrc"
fi

if [ -f "$CFG.bak-$STAMP" ]; then
    echo "Backup of the old config: $CFG.bak-$STAMP"
fi
echo "Open a fresh terminal, then run: opencode"
