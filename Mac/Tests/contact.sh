#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
app="$PWD/底下那仨·偷看你上班.app"
work="$(python3 ../tools/offscreen_review.py work trio-contact)"
mkdir -p Review/过程/桌面联动
sources=()
for file in Player/*.swift; do
    if [[ "$file" != Player/main.swift && "$file" != Player/MacInputs.swift && "$file" != Player/MediaState.swift ]]; then sources+=("$file"); fi
done
swiftc -j 6 -swift-version 5 -O -parse-as-library "${sources[@]}" Tests/Contact.swift -o "$work/contact"
{
    shasum -a 256 "$app"/Contents/MacOS/VisitLive
    "$work/contact" "$app/Contents/Resources"
} | tee Review/过程/桌面联动/点击与换装.txt
