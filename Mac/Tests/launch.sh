#!/bin/bash
# Optionally compare two Player trees. Both use the current app's resources
# unless a second bundle is supplied for a change of encoding.
set -euo pipefail
if [[ $# -gt 2 ]]; then echo "Usage: bash launch.sh [earlier-Player [earlier.app]]" >&2; exit 2; fi
if [[ $# -ge 1 ]]; then baseline="$(cd "$1" && pwd)"; fi
if [[ $# == 2 ]]; then bundle="$(cd "$2" && pwd)"; fi
cd "$(dirname "$0")/.."
out="$(python3 ../tools/offscreen_review.py work launch)"
echo "$out"
app="$PWD/底下那仨.app/Contents"
codesign --verify --strict --deep "$PWD/底下那仨.app"
shasum -a 256 "$app/MacOS/VisitLive" Player/*.swift Tests/{Surface,LaunchChecks}.swift >"$out/inputs.sha256"
compile() {
    local name="$1" path="$2" file
    local src=()
    for file in "$path"/*.swift; do
        case "$file" in
            */main.swift|*/MacInputs.swift|*/MediaState.swift) continue ;;
        esac
        src+=("$file")
    done
    swiftc -swift-version 5 -O -j 5 -parse-as-library "${src[@]}" \
        Tests/{Surface,LaunchChecks}.swift -o "$out/$name"
}
compile current Player
if [[ $# == 0 ]]; then
    runs=(current)
else
    compile earlier "$baseline"
    shasum -a 256 "$baseline"/*.swift >>"$out/inputs.sha256"
    if [[ $# == 2 ]]; then
        codesign --verify --strict --deep "$bundle"
        shasum -a 256 "$bundle/Contents/MacOS/VisitLive" >>"$out/inputs.sha256"
    fi
    runs=()
    for _ in 1 2 3; do runs+=(earlier current current earlier); done
fi
i=0
for name in "${runs[@]}"; do
    i=$((i+1))
    csv=$(printf '%s/%02d-%s.csv' "$out" "$i" "$name")
    assets="$app/Resources"
    if [[ "$name" == earlier && $# == 2 ]]; then assets="$bundle/Contents/Resources"; fi
    "$out/$name" "$assets" >"$csv"
    awk -F, -v run="$i $name" '$2=="composite"{print run, $4, "ms"}' "$csv"
done
if [[ $# != 0 ]]; then
    # Keep the frame stream on a dedicated descriptor. The encoder runs in
    # a separate pass after all timing runs so it cannot affect the results.
    "$out/current" "$app/Resources" --film 3>&1 >"$out/render.csv" |
        ffmpeg -nostdin -xerror -v error -f rawvideo -pixel_format bgra -video_size 1280x552 -framerate 60 -i - \
          -c:v ffv1 -level 3 -pix_fmt bgra -threads 3 "$out/open.mkv"
fi
shasum -a 256 -c "$out/inputs.sha256" >"$out/verified.log"
python3 -B Tests/launch.py "$out" | tee "$out/results.log"
