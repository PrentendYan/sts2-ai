#!/bin/sh
# Checks every *.pt in the weights folder against SpireNet-SHA256SUMS.txt (from github.com/YuuLuo/spirenet models/SHA256SUMS, v2.1).
set -u
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
SUMS="$HERE/SpireNet-SHA256SUMS.txt"
DIR="${1:-$HOME/Library/Application Support/SpireAdvisor/models}"
bad=0; n=0
for f in "$DIR"/*.pt; do
    [ -f "$f" ] || continue
    n=$((n + 1)); name=$(basename "$f")
    want=$(awk -v n="$name" '$2 == n {print $1}' "$SUMS")
    got=$(shasum -a 256 "$f" | awk '{print $1}')
    if [ -z "$want" ]; then echo "未知文件(不在 v2.1 清单里): $name"; bad=1
    elif [ "$want" = "$got" ]; then echo "OK   $name"
    else echo "坏的 $name (sha256 不符, 请重新下载)"; bad=1; fi
done
[ "$n" -gt 0 ] || { echo "权重目录里没有 .pt: $DIR"; exit 1; }
exit $bad
