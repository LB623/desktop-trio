#!/bin/bash
# Pinned arm64 CPU renderer. The SDK stays in the build cache.
set -euo pipefail
src="$(cd "$(dirname "$0")" && pwd)"
out="$src/../.build/Ink"
sdk="$out/sdk"
mkdir -p "$sdk"
cd "$sdk"
fetch() {
    local file="$1" url="$2" digest="$3"
    if ! test -s "$file"; then
        curl --fail --location --retry 3 --silent --show-error "$url" -o "$file.part"
        echo "$digest  $file.part" | shasum -a 256 -c -
        mv "$file.part" "$file"
    fi
    echo "$digest  $file" | shasum -a 256 -c -
}
fetch headers.tar.gz https://codeload.github.com/rust-skia/skia/tar.gz/37e26f9cc16e89c8f28d386e6748e43475f7e4a9 \
    31f33c727c252352a369781b0a1b3df938e06f02d914d2cf523c0171ba384d59
fetch skia.tar.gz https://github.com/rust-skia/skia-binaries/releases/download/0.93.1/skia-binaries-319323662b1685a112f5-aarch64-apple-darwin-jpegd-jpege-pdf.tar.gz \
    4353905fe45f91dd75cb735133ba48318ec91529e7b8646b8be8dfbc64bf65a9
tar -xzf headers.tar.gz --strip-components=1 '*/include/*' '*/modules/skcms/*.h'
tar -xzf skia.tar.gz skia-binaries/libskia.a skia-binaries/LICENSE_SKIA
cp skia-binaries/LICENSE_SKIA "$out/"
xcrun clang++ -std=c++20 -DNDEBUG -O3 -ffp-contract=off -arch arm64 -mmacosx-version-min=13.0 \
    -I. -dynamiclib "$src/Replay.cpp" skia-binaries/libskia.a -Wl,-dead_strip \
    -Wl,-install_name,@rpath/libTrioInk.dylib -Wl,-exported_symbol,_TrioRaster -Wl,-exported_symbol,_TrioReplay \
    -framework Foundation -framework CoreGraphics -framework CoreText -framework CoreFoundation \
    -framework CoreServices -lz -o "$out/libTrioInk.dylib"
codesign --force --sign - "$out/libTrioInk.dylib"
