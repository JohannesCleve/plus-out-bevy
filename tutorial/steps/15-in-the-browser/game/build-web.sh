#!/usr/bin/env bash
# Builds the game for the browser into game/web/dist.
#
#     game/build-web.sh                 a build to try out
#     game/build-web.sh wasm-release    a smaller build to publish
set -euo pipefail
cd "$(dirname "$0")/.."

profile="${1:-release}"
cargo build -p plus_out --profile "$profile" --target wasm32-unknown-unknown

rm -rf game/web/dist
wasm-bindgen --target web --no-typescript --out-dir game/web/dist --out-name plus_out \
    "target/wasm32-unknown-unknown/$profile/plus_out.wasm"
if [ "$profile" = wasm-release ]; then
    wasm-opt -Oz -o game/web/dist/plus_out_bg.wasm game/web/dist/plus_out_bg.wasm
fi
cp game/web/index.html game/web/dist/
cp -R game/assets game/web/dist/assets
