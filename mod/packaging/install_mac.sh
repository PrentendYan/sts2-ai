#!/bin/sh
# SpireAdvisor (Mac package) installer. Copies ./SpireAdvisor into <SlayTheSpire2.app>/Contents/MacOS/mods/SpireAdvisor,
# keeps an existing SpireAdvisor.config.json, never touches other mods, and creates the weights folder
# ~/Library/Application Support/SpireAdvisor/models (outside the game, survives game updates).
# Usage: sh install_mac.sh [/path/to/SlayTheSpire2.app]
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
SRC="$HERE/SpireAdvisor"
APP="${1:-${STS2_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Slay the Spire 2/SlayTheSpire2.app}}"
MODELS="$HOME/Library/Application Support/SpireAdvisor/models"

[ -f "$SRC/SpireAdvisor.dll" ] && [ -f "$SRC/SpireAdvisor.json" ] || { echo "Error: $SRC not found (run this from the extracted folder)" >&2; exit 1; }
[ -d "$APP/Contents/MacOS" ] || { echo "Error: not a game app: $APP" >&2; echo "Usage: sh install_mac.sh \"/your/path/SlayTheSpire2.app\"" >&2; exit 1; }
RI="$APP/Contents/Resources/release_info.json"
if [ -f "$RI" ]; then
    grep -Eq '"version"[[:space:]]*:[[:space:]]*"v0\.114\.0"' "$RI" || { echo "Error: game version is not v0.114.0 (see $RI); this package only supports v0.114.0" >&2; exit 1; }
else
    echo "Warning: $RI not found, cannot verify game version; continuing install" >&2
fi

DST="$APP/Contents/MacOS/mods/SpireAdvisor"
CFG_KEEP=""
if [ -f "$DST/SpireAdvisor.config.json" ]; then CFG_KEEP=$(mktemp); cp -p "$DST/SpireAdvisor.config.json" "$CFG_KEEP"; fi
mkdir -p "$APP/Contents/MacOS/mods" || { echo "Error: cannot write to the app. Allow 'Terminal' under System Settings > Privacy & Security > App Management, then retry" >&2; exit 1; }
rm -rf -- "$DST"
cp -R "$SRC" "$DST"
chmod +x "$DST/server/start_server.sh"
xattr -dr com.apple.quarantine "$DST" 2>/dev/null || true
if [ -n "$CFG_KEEP" ]; then cp -p "$CFG_KEEP" "$DST/SpireAdvisor.config.json"; rm -f "$CFG_KEEP"; echo "Kept existing settings SpireAdvisor.config.json"
else
    # Default to CPU inference: on Apple GPU (mps) some checkpoints fail to load ("not supported for torch.int64").
    printf '{\n  "server_device": "cpu",\n  "autoplay_enabled": false,\n  "autoplay_auto_restart": false\n}\n' > "$DST/SpireAdvisor.config.json"
fi

mkdir -p "$MODELS"
echo "Installed mod -> $DST"
echo "Weights dir   -> $MODELS"
N=$(ls "$MODELS"/*.pt 2>/dev/null | wc -l | tr -d ' ')
if [ "$N" = "0" ]; then
    echo "Next: put the SpireNet v2.1 *-ema.pt files into the weights dir above, then run sh verify_weights.sh"
else
    sh "$HERE/verify_weights.sh" || true
fi
