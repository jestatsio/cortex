#!/bin/sh
# cortex codex setup -- adds the Cortex provider to Codex.
# Usage:  curl -fsSL https://cortex.jestats.io/codex.sh | sh
# The API key comes from $CORTEX_API_KEY if set, otherwise you are prompted.
# The key is stored in ~/.zshrc as CORTEX_API_KEY, which Codex reads.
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

DIR="$HOME/.codex"
mkdir -p "$DIR"
CFG="$DIR/config.toml"
STAMP=$(date +%Y%m%d-%H%M%S)
touch "$CFG"
cp "$CFG" "$CFG.bak-$STAMP"

HAD_PROVIDER=0
grep -q '^\[model_providers\.cortex\]' "$CFG" && HAD_PROVIDER=1
HAD_DEFAULT=0
grep -q '^model_provider' "$CFG" && HAD_DEFAULT=1

TMP=$(mktemp)
{
    if [ "$HAD_DEFAULT" -eq 0 ]; then
        printf 'model = "Inkling-2-Mini-oQ4e-mtp"\n'
        printf 'model_provider = "cortex"\n\n'
    fi
    cat "$CFG"
    if [ "$HAD_PROVIDER" -eq 0 ]; then
        printf '\n[model_providers.cortex]\n'
        printf 'name = "Cortex"\n'
        printf 'base_url = "https://cortex.jestats.io/v1"\n'
        printf 'wire_api = "responses"\n'
        printf 'env_key = "CORTEX_API_KEY"\n'
    fi
} > "$TMP"
mv "$TMP" "$CFG"

if [ "$HAD_PROVIDER" -eq 0 ]; then
    echo "Added the Cortex provider to ~/.codex/config.toml"
fi
if [ "$HAD_DEFAULT" -eq 0 ]; then
    echo "Set Cortex as the default provider in ~/.codex/config.toml"
else
    echo "Left your existing default provider alone."
    echo "To switch by hand, put these at the top of ~/.codex/config.toml:"
    echo '  model = "Inkling-2-Mini-oQ4e-mtp"'
    echo '  model_provider = "cortex"'
fi

ZRC="$HOME/.zshrc"
touch "$ZRC"
if grep -q '^export CORTEX_API_KEY=' "$ZRC"; then
    echo "CORTEX_API_KEY is already in ~/.zshrc (left as-is)."
else
    printf '\nexport CORTEX_API_KEY=%s\n' "$KEY" >> "$ZRC"
    echo "Added CORTEX_API_KEY to ~/.zshrc"
fi

echo "Backup of the old config: $CFG.bak-$STAMP"
echo "Open a fresh terminal, then run: codex"
echo "A warning that Codex has no metadata for the model name is harmless."
