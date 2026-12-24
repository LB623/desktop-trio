#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
app="$PWD/底下那仨·偷看你上班.app/Contents"
work="$(python3 ../tools/offscreen_review.py work trio-dream)"
mkdir -p Review/过程/摸鱼离屏
sources=()
for file in Player/*.swift; do
    case "$file" in
        Player/main.swift|Player/MacInputs.swift|Player/MediaState.swift) continue ;;
    esac
    sources+=("$file")
done
swiftc -j 6 -swift-version 5 -O -parse-as-library "${sources[@]}" Tests/DreamChecks.swift -o "$work/check"
{
    shasum -a 256 "$app/MacOS/VisitLive"
    "$work/check" "$app/Resources"
} 2>&1 | tee Review/过程/摸鱼离屏/互动检查.txt
