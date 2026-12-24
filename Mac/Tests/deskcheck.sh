#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
app="$PWD/底下那仨·偷看你上班.app/Contents"
work="$(python3 ../tools/offscreen_review.py work trio-desk)"
mkdir -p Review/过程/上班离屏
src=()
for file in Player/*.swift; do
    case "$file" in
        Player/main.swift|Player/MacInputs.swift|Player/MediaState.swift) continue ;;
    esac
    src+=("$file")
done
swiftc -swift-version 5 -O -j 6 -parse-as-library "${src[@]}" Tests/DeskChecks.swift -o "$work/check"
{
    echo "$work"
    shasum -a 256 "$app/MacOS/VisitLive" "${src[@]}" Tests/DeskChecks.swift
    "$work/check" "$app/Resources"
} 2>&1 | tee Review/过程/上班离屏/持续反馈验收.txt
