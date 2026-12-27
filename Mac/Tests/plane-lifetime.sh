#!/bin/bash
# Retain and release individual immutable WorkPlane images without mounting a window.
set -euo pipefail
cd "$(dirname "$0")/.."
app="${1:-底下那仨.app}"
out="$(python3 ../tools/offscreen_review.py work plane-lifetime)"
echo "$out"
export TMPDIR="${out#"$PWD"/}/"
codesign --verify --deep --strict "$app"
export TRIO_INK_LIBRARY="$app/Contents/Frameworks/libTrioInk.dylib"
src=()
for file in Player/*.swift; do
    case "$file" in */main.swift|*/MacInputs.swift|*/MediaState.swift) continue ;; esac
    src+=("$file")
done
src+=(Pocket/{PocketWire,PocketScene}.swift Tests/{Surface,PlaneLifetime}.swift)
shasum -a 256 "$app/Contents/MacOS/VisitLive" "$app/Contents/Resources/SceneSampling.bin" \
    "$TRIO_INK_LIBRARY" "${src[@]}" Tests/plane-lifetime.sh > "$out/inputs.sha256"
swiftc -swift-version 5 -O -j 2 -whole-module-optimization -parse-as-library \
    -module-cache-path "$out/modules" "${src[@]}" -o "$out/check"
"$out/check" "$app/Contents/Resources" 2>&1 | tee "$out/lifetime.log"
codesign --verify --deep --strict "$app"
shasum -a 256 -c "$out/inputs.sha256" > "$out/verified.log"
