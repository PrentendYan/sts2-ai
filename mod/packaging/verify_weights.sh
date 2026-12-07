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
    if [ -z "$want" ]; then echo "UNKNOWN file (not in the v2.1 list): $name"; bad=1
    elif [ "$want" = "$got" ]; then echo "OK   $name"
    else echo "BAD  $name (sha256 mismatch, download it again)"; bad=1; fi
done
[ "$n" -gt 0 ] || { echo "No .pt files in weights dir: $DIR"; exit 1; }
exit $bad
