#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
app="$PWD/底下那仨·偷看你上班.app/Contents"
work="$(python3 ../tools/offscreen_review.py work trio-retort)"
out="${RESULTS:-Review/过程/串门离屏}"
mkdir -p "$out"
sources=()
for file in Player/*.swift; do
    case "$file" in
        Player/main.swift|Player/MacInputs.swift|Player/MediaState.swift) continue ;;
    esac
    sources+=("$file")
done
swiftc -j 6 -swift-version 5 -O -parse-as-library "${sources[@]}" Tests/RetortChecks.swift -o "$work/check"
{
    shasum -a 256 "$app/MacOS/VisitLive" "${sources[@]}" Tests/RetortChecks.swift
    "$work/check" "$app/Resources"
} 2>&1 | tee "$out/回敬互动.txt"
