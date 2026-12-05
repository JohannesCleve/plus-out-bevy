#!/usr/bin/env bash
# Builds the game for the browser into web/dist.
# Usage: ./build-web.sh [release|wasm-release]
set -euo pipefail
cd "$(dirname "$0")"

PROFILE="${1:-release}"
ROOT="$(cd .. && pwd)"
WASM="$ROOT/target/wasm32-unknown-unknown/$PROFILE/plus_out.wasm"

cargo build -p plus_out --profile "$PROFILE" --target wasm32-unknown-unknown

rm -rf web/dist
mkdir -p web/dist
"$ROOT/.tools/bin/wasm-bindgen" --target web --out-dir web/dist --out-name plus_out "$WASM"
cp web/index.html web/dist/
cp -R assets web/dist/assets

ls -l web/dist
