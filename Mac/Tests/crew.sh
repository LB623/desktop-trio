#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
app="$PWD/底下那仨.app/Contents"
out="$(python3 ../tools/offscreen_review.py work crew)"
echo "$out"
src=()
for file in Player/*.swift; do
    case "$file" in
        Player/main.swift|Player/MacInputs.swift|Player/MediaState.swift) continue ;;
    esac
    src+=("$file")
done
swiftc -swift-version 5 -O -j 5 -parse-as-library "${src[@]}" Tests/{Surface,CrewChecks,CrewFilm}.swift -o "$out/film"
shasum -a 256 "$app/MacOS/VisitLive" "${src[@]}" Tests/{Surface,CrewChecks,CrewFilm}.swift >"$out/inputs.sha256"
if [[ "${1:-}" == "--fallback" ]]; then
    # Copy only the resources used by the table. Never edit a signed bundle.
    mkdir "$out/table"
    cp -R "$app/Resources"/{Show,Events,Hatch,Characters,Props} "$out/table/"
    mv "$out/table/Hatch/indigo/tracks.json" "$out/table/Hatch/indigo/unavailable"
    mv "$out/table/Events/ember/tracks.json" "$out/table/Events/ember/unavailable"
    "$out/film" "$app/Resources" "$out" --fallback 2>&1 | tee "$out/fallback.log"
    exit 0
fi
if [[ "${1:-}" == "--check" ]]; then
    "$out/film" "$app/Resources" "$out" --check 2>&1 | tee "$out/checks.log"
    exit 0
fi
"$out/film" "$app/Resources" "$out" "$@" 2>"$out/checks.log" |
    ffmpeg -nostdin -v error -f rawvideo -pixel_format bgra -video_size 1280x552 -framerate 60 -i - \
      -filter_complex_threads 2 -filter_complex "[0:v]split[raw][pm];[pm]$(python3 Tests/alpha.py)split[a][b];color=c=0xFAEFD9:s=1280x552:r=60[light];color=c=0x272D45:s=1280x552:r=60[dark];[light][a]overlay=shortest=1:alpha=premultiplied:format=rgb[lo];[dark][b]overlay=shortest=1:alpha=premultiplied:format=rgb[hi];[lo][hi]vstack,format=yuv420p,split[normal][repeat];[repeat]setpts=2*N,fps=60:round=up[slow]" \
      -map '[raw]' -c:v ffv1 -level 3 -pix_fmt bgra -threads 3 "$out/crew.mkv" \
      -map '[normal]' -threads 3 -c:v libx264 -crf 13 -preset veryfast -movflags +faststart "$out/normal.mp4" \
      -map '[slow]' -threads 3 -c:v libx264 -crf 13 -preset veryfast -movflags +faststart "$out/slow.mp4" || { head -8 "$out/checks.log";exit 1; }
cat "$out/checks.log"
python3 Tests/crewPreview.py "$out" | tee "$out/preview.log"
