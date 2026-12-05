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
# wasm-release is the build to publish. wasm-opt drops the function names and
# shrinks the code, which brings the file under the host's 25 MiB limit.
if [ "$PROFILE" = wasm-release ]; then
    "$ROOT/.tools/npm/node_modules/.bin/wasm-opt" -Oz \
        -o web/dist/plus_out_bg.wasm web/dist/plus_out_bg.wasm
fi
cp web/index.html web/dist/
cp -R assets web/dist/assets

ls -l web/dist
