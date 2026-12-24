#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
app="$PWD/底下那仨·偷看你上班.app/Contents"
work="$(python3 ../tools/offscreen_review.py work visit-bounds)"
src=()
for f in Player/*.swift; do
    case "$f" in Player/main.swift|Player/MacInputs.swift|Player/MediaState.swift) continue;; esac
    src+=("$f")
done
swiftc -j 6 -swift-version 5 -O -parse-as-library "${src[@]}" Tests/AirBounds.swift -o "$work/bounds"
mkdir -p Review/过程/串门离屏
{
    shasum -a 256 "$app/MacOS/VisitLive"
    "$work/bounds" "$app/Resources"
} 2>&1 | tee Review/过程/串门离屏/屏边检查.txt
