#!/usr/bin/env bash
# Takes chapter 1's picture of the finished game in a native run, then puts
# game/src/main.rs back as it was. Starts with no save, so it shows a fresh
# board 1.
# Usage: tutorial/tools/game-shot/run.sh OUT.png
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$HERE/../../.." && pwd)"
OUT="$(cd "$(dirname "$1")" && pwd)/$(basename "$1")"
SAVE_DIR="$HOME/Library/Preferences/plus_out"
LOG="$ROOT/target/game-shot.log"
KEPT="$ROOT/target/game-shot-main.rs"

if [ -e "$SAVE_DIR" ]; then
    echo "a real save folder exists at $SAVE_DIR, stopping" >&2
    exit 1
fi
cleanup() {
    rm -rf "$SAVE_DIR"
    cp "$KEPT" "$ROOT/game/src/main.rs"
    rm -f "$ROOT/game/src/shot.rs"
}
mkdir -p "$ROOT/target"
cp "$ROOT/game/src/main.rs" "$KEPT"
trap cleanup EXIT

cp "$HERE/shot.rs" "$ROOT/game/src/shot.rs"
sed -i '' 's/^mod sound;$/mod shot;\nmod sound;/' "$ROOT/game/src/main.rs"
sed -i '' 's/^\(        \.add_plugins((stars::plugin, save::plugin))\)$/\1\n        .add_plugins(shot::plugin)/' "$ROOT/game/src/main.rs"
grep -q "mod shot;" "$ROOT/game/src/main.rs"
grep -q "shot::plugin" "$ROOT/game/src/main.rs"

cargo build -q -p plus_out --release --offline --manifest-path "$ROOT/Cargo.toml"
cd "$ROOT/game"
SHOT_PATH="$OUT" BEVY_ASSET_ROOT="$ROOT/game" "$ROOT/target/release/plus_out" > "$LOG" 2>&1 || true
grep -o "SHOT.*\|ERROR.*\|WARN.*" "$LOG" || true
