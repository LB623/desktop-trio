#!/bin/bash
# Each selection starts a new headless process. Pass a second Player tree and
# bundle to exercise an earlier build of the same roster.
set -euo pipefail
cd "$(dirname "$0")/.."
src="${1:-Player}"
app="${2:-底下那仨.app}"
out="$(python3 ../tools/offscreen_review.py work presence)"
echo "$out"
codesign --verify --deep --strict "$app"
sources=()
for file in "$src"/*.swift; do
    case "$file" in */main.swift|*/MacInputs.swift|*/MediaState.swift) continue ;; esac
    sources+=("$file")
done
sources+=(Pocket/{PocketWire,PocketScene}.swift Tests/{Presence,Surface}.swift)
shasum -a 256 "$app/Contents/MacOS/VisitLive" "${sources[@]}" > "$out/inputs.sha256"
swiftc -O -j 4 -swift-version 5 -parse-as-library "${sources[@]}" -o "$out/run"
for mode in pair workers bunny seal table six; do
    "$out/run" "$app/Contents/Resources" "$mode" > "$out/$mode.csv"
    tail -1 "$out/$mode.csv"
done
shasum -a 256 -c "$out/inputs.sha256" > "$out/verified.log"
