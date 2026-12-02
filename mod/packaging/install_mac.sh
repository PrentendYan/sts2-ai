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

[ -f "$SRC/SpireAdvisor.dll" ] && [ -f "$SRC/SpireAdvisor.json" ] || { echo "错误: 找不到 $SRC (请在解压后的文件夹里运行)" >&2; exit 1; }
[ -d "$APP/Contents/MacOS" ] || { echo "错误: 不是游戏 app: $APP" >&2; echo "用法: sh install_mac.sh \"/你的路径/SlayTheSpire2.app\"" >&2; exit 1; }
RI="$APP/Contents/Resources/release_info.json"
if [ -f "$RI" ]; then
    grep -Eq '"version"[[:space:]]*:[[:space:]]*"v0\.114\.0"' "$RI" || { echo "错误: 游戏版本不是 v0.114.0 (见 $RI), 本包只支持 v0.114.0" >&2; exit 1; }
else
    echo "警告: 没找到 $RI, 无法核对游戏版本, 继续安装" >&2
fi

DST="$APP/Contents/MacOS/mods/SpireAdvisor"
CFG_KEEP=""
if [ -f "$DST/SpireAdvisor.config.json" ]; then CFG_KEEP=$(mktemp); cp -p "$DST/SpireAdvisor.config.json" "$CFG_KEEP"; fi
mkdir -p "$APP/Contents/MacOS/mods" || { echo "错误: 无法写入 app。到 系统设置 > 隐私与安全性 > App 管理 里允许「终端」后重试" >&2; exit 1; }
rm -rf -- "$DST"
cp -R "$SRC" "$DST"
chmod +x "$DST/server/start_server.sh"
xattr -dr com.apple.quarantine "$DST" 2>/dev/null || true
if [ -n "$CFG_KEEP" ]; then cp -p "$CFG_KEEP" "$DST/SpireAdvisor.config.json"; rm -f "$CFG_KEEP"; echo "保留了原有设置 SpireAdvisor.config.json"
else
    # Default to CPU inference: on Apple GPU (mps) some checkpoints fail to load ("not supported for torch.int64").
    printf '{\n  "server_device": "cpu",\n  "autoplay_enabled": false,\n  "autoplay_auto_restart": false\n}\n' > "$DST/SpireAdvisor.config.json"
fi

mkdir -p "$MODELS"
echo "已安装 mod -> $DST"
echo "权重目录   -> $MODELS"
N=$(ls "$MODELS"/*.pt 2>/dev/null | wc -l | tr -d ' ')
if [ "$N" = "0" ]; then
    echo "下一步: 把 SpireNet v2.1 的 *-ema.pt 放进上面的权重目录, 再运行 sh verify_weights.sh"
else
    sh "$HERE/verify_weights.sh" || true
fi
