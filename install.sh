#!/usr/bin/env bash
# Install sitedown — symlinks the script into ~/.local/bin
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
DEST="${HOME}/.local/bin/sitedown"

mkdir -p "$(dirname "$DEST")"
chmod +x "${SCRIPT_DIR}/sitedown.py"
ln -sf "${SCRIPT_DIR}/sitedown.py" "$DEST"

echo "installed → $DEST"

# Check if ~/.local/bin is on PATH
if ! echo "$PATH" | tr ':' '\n' | grep -qx "${HOME}/.local/bin"; then
    echo "note: ~/.local/bin is not on your PATH"
    echo "add this to your shell profile:"
    echo "  export PATH=\"\$HOME/.local/bin:\$PATH\""
fi
