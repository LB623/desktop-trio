#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
app="${1:-底下那仨·奶糖.app}"
out="$(python3 ../tools/offscreen_review.py work solo-film)"
echo "$out"
codesign --verify --deep --strict "$app"
if test -s "$app/Contents/Frameworks/libTrioInk.dylib"; then
    export TRIO_INK_LIBRARY="$app/Contents/Frameworks/libTrioInk.dylib"
fi
sources=(Player/{Frames,Friends,Personal,FriendPlane,FriendCanvas,Keepsakes,Placement}.swift Tests/{Surface,SoloFilm}.swift)
shasum -a 256 "$app/Contents/MacOS/Solo" "${sources[@]}" >"$out/inputs.sha256"
swiftc -D TRIO_SOLO -O -parse-as-library -swift-version 5 "${sources[@]}" -o "$out/run"
"$out/run" "$app/Contents/Resources" >"$out/timing.csv"
tail -2 "$out/timing.csv"
if [[ "${2:-}" != --check ]]; then
    "$out/run" "$app/Contents/Resources" --film 3>&1 >"$out/render.csv" |
      ffmpeg -v error -xerror -f rawvideo -pix_fmt bgra -s 160x204 -r 60 -i - -c:v ffv1 -pix_fmt bgra "$out/raw.mkv"
    diff <(tail -1 "$out/timing.csv" | cut -d' ' -f1-3) <(tail -1 "$out/render.csv" | cut -d' ' -f1-3)
    Art/.venv/bin/python -B Tests/soloPreview.py "$app/Contents/Resources" "$out"
fi
shasum -a 256 -c "$out/inputs.sha256" >"$out/verified.log"
