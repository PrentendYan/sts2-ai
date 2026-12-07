#!/bin/sh
# Removes ONLY <SlayTheSpire2.app>/Contents/MacOS/mods/SpireAdvisor. Weights, settings and the Python env
# (~/Library/Application Support/SpireAdvisor, ~/.spireadvisor) are kept; delete them by hand if wanted.
set -eu
APP="${1:-${STS2_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Slay the Spire 2/SlayTheSpire2.app}}"
DST="$APP/Contents/MacOS/mods/SpireAdvisor"
if [ -d "$DST" ]; then rm -rf -- "$DST"; echo "Removed $DST"; else echo "Not installed: $DST"; fi
