#!/bin/bash
# Two Metal passes share the same gesture script. Optionally compare the
# disabled pass with an older Player directory and its signed bundle.
set -euo pipefail
if [[ $# -eq 2 ]]; then
    baseline="$(cd "$1" && pwd)"
    original="$(cd "$2" && pwd)"
elif [[ $# -ne 0 && "${1:-}" != --check ]]; then
    echo "Usage: bash sparks.sh [--check | earlier-Player earlier.app]" >&2
    exit 2
fi
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
app="$PWD/底下那仨.app"
out="$(python3 ../tools/offscreen_review.py work sparks)"
echo "$out"
codesign --verify --deep --strict "$app"
shasum -a 256 "$app/Contents/MacOS/VisitLive" Player/*.swift Pocket/*.swift \
    Tests/{Surface,SparkFilm,SparkChecks}.swift Tests/{check_helmet,sparkPreview}.py > "$out/inputs.sha256"
compile() {
    local target="$1" folder="$2" f
    local src=()
    for f in "$folder"/*.swift; do
        case "$f" in
            */main.swift|*/MacInputs.swift|*/MediaState.swift) continue ;;
        esac
        src+=("$f")
    done
    if [[ "$target" == now ]]; then src+=(-D SPARKS Tests/SparkChecks.swift); fi
    swiftc -j 5 -swift-version 5 -O -parse-as-library "${src[@]}" Pocket/{PocketScene,PocketWire}.swift \
        Tests/{Surface,SparkFilm}.swift -o "$out/$target"
}
assets="$app/Contents/Resources"
compile now Player
python3 Tests/check_helmet.py | tee "$out/helmet.log"
"$out/now" "$assets" "$out" check 2>&1 | tee "$out/check.log"
if [[ "${1:-}" == --check ]]; then exit 0; fi
if [[ $# -eq 2 ]]; then
    codesign --verify --deep --strict "$original"
    shasum -a 256 "$original/Contents/MacOS/VisitLive" "$baseline"/*.swift >> "$out/inputs.sha256"
    compile earlier "$baseline"
    "$out/earlier" "$original/Contents/Resources" "$out" previous
fi
"$out/now" "$assets" "$out" timing
for mode in off on; do
    "$out/now" "$assets" "$out" "$mode" |
        ffmpeg -nostdin -xerror -v error -f rawvideo -pixel_format bgra -video_size 1280x552 \
           -framerate 60 -i - -threads 3 -c:v ffv1 -level 3 -pix_fmt bgra "$out/$mode.mkv"
done
ffmpeg -nostdin -xerror -v error -i "$out/on.mkv" -filter_complex_threads 3 \
    -filter_complex "[0:v]settb=1/60,setpts=N,$(python3 Tests/alpha.py)split[a][b];color=c=0xFAEFD9:s=1280x552:r=60[light];color=c=0x272D45:s=1280x552:r=60[dark];[light][a]overlay=shortest=1:alpha=premultiplied:format=rgb[lo];[dark][b]overlay=shortest=1:alpha=premultiplied:format=rgb[hi];[lo][hi]vstack,format=yuv420p,split=3[normal][repeat][small];[repeat]setpts=2*N,fps=60:round=up[slow];[small]scale=640:552:flags=area[native]" \
    -map '[normal]' -threads 2 -c:v libx264 -crf 13 -preset veryfast "$out/normal.mp4" \
    -map '[slow]' -threads 2 -c:v libx264 -crf 13 -preset veryfast "$out/slow.mp4" \
    -map '[native]' -threads 2 -c:v libx264 -crf 13 -preset veryfast "$out/1x.mp4"
shasum -a 256 -c "$out/inputs.sha256" > "$out/verified.log"
python3 Tests/sparkPreview.py "$out" | tee "$out/report.log"
