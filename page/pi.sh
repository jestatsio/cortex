#!/bin/sh
# cortex pi setup -- adds the Cortex provider to Pi and makes it the default.
# Usage:  curl -fsSL https://cortex.jestats.io/pi.sh | sh
# The API key comes from $CORTEX_API_KEY if set, otherwise you are prompted.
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

DIR="$HOME/.pi/agent"
mkdir -p "$DIR"
STAMP=$(date +%Y%m%d-%H%M%S)

CORTEX_API_KEY_VALUE="$KEY" python3 - "$DIR" "$STAMP" <<'PY'
import json, os, shutil, sys

d, stamp = sys.argv[1], sys.argv[2]
key = os.environ["CORTEX_API_KEY_VALUE"]

def load(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}

def save(path, data):
    if os.path.exists(path):
        shutil.copy2(path, f"{path}.bak-{stamp}")
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
        f.write("\n")

models_path = os.path.join(d, "models.json")
models = load(models_path)
models.setdefault("providers", {})["cortex"] = {
    "name": "Cortex",
    "baseUrl": "https://cortex.jestats.io/v1",
    "apiKey": key,
    "api": "openai-completions",
    "models": [
        {"id": "Inkling-2-Mini-oQ4e-mtp", "name": "Inkling 2 Mini", "contextWindow": 1048576},
        {"id": "qwen3.8-27b", "name": "Qwen 3.8 27B", "contextWindow": 262144},
    ],
}
save(models_path, models)

settings_path = os.path.join(d, "settings.json")
settings = load(settings_path)
settings["defaultProvider"] = "cortex"
settings["defaultModel"] = "Inkling-2-Mini-oQ4e-mtp"
save(settings_path, settings)

print("Cortex is set up in Pi, with Inkling 2 Mini as the default model.")
print("Backups of anything replaced sit next to the originals (.bak-*).")
print("Run: pi")
PY
