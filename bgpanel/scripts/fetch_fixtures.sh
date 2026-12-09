#!/bin/sh
# Download real Power.log samples (scrubbed) into tests/fixtures/real/. Skips existing files.
set -eu
BASE="https://raw.githubusercontent.com/KBroneZ/tavern-ledger/70ad9fb90f8fba32b3ea9bfe658701870715b419/crates/bg-parser/tests/data/real"
DEST="$(cd "$(dirname "$0")/.." && pwd)/tests/fixtures/real"
mkdir -p "$DEST"
for f in b253216_solo.log b253216_solo.json b254477_solo.log b254477_solo.json; do
  if [ -f "$DEST/$f" ]; then
    echo "skip $f"
  else
    echo "fetch $f"
    curl -fsSL "$BASE/$f" -o "$DEST/$f"
  fi
done
