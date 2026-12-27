#!/bin/bash
# Compare actual interruption paths and reject inconsistent release tables.
set -euo pipefail
if [[ $# != 2 ]]; then
    echo 'Usage: bash Tests/lift-checks.sh JSON-resources signed-app' >&2
    exit 2
fi
legacy="$(cd "$1" && pwd)"
app="$(cd "$2" && pwd)"
cd "$(dirname "$0")/.."
out="$(python3 ../tools/offscreen_review.py work lift-checks)"
echo "$out"
codesign --verify --strict --deep "$app"
export TRIO_INK_LIBRARY="$app/Contents/Frameworks/libTrioInk.dylib"
src=()
for file in Player/*.swift; do
    case "$file" in */main.swift|*/MacInputs.swift|*/MediaState.swift) continue ;; esac
    src+=("$file")
done
src+=(Pocket/{PocketWire,PocketScene}.swift Tests/LiftChecks.swift)
shasum -a 256 "$app/Contents/MacOS/VisitLive" "$TRIO_INK_LIBRARY" "${src[@]}" >"$out/inputs.sha256"
swiftc -swift-version 5 -O -j 1 -parse-as-library -whole-module-optimization "${src[@]}" -o "$out/test"
"$out/test" "$legacy" "$app/Contents/Resources" "$out/fixtures" | tee "$out/comparison.log"
shasum -a 256 -c "$out/inputs.sha256" >"$out/verified.log"
