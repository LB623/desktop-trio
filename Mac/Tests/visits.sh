#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
app="$PWD/底下那仨.app/Contents"
out="${RESULTS:-$PWD/Review/过程/串门离屏}"
work="$(python3 ../tools/offscreen_review.py work visit-film)"
mkdir -p "$out"
echo "$work"
src=()
for f in Player/*.swift; do
    case "$f" in
        Player/main.swift|Player/MacInputs.swift|Player/MediaState.swift) continue;;
    esac
    src+=("$f")
done
swiftc -j 6 -O -swift-version 5 -parse-as-library "${src[@]}" Tests/VisitFilm.swift -o "$work/play"
if [ "$#" -eq 0 ]; then
    for mode in retort intercept cheer slip mirror auto far stackback upback relay reverse dodge stack up; do
        set -- "$@" "$mode" "${mode}half"
    done
fi
{
    echo "$work"
    shasum -a 256 "$app/MacOS/VisitLive"
    for mode in "$@"; do
        echo "$mode"
        "$work/play" "$app/Resources" "$mode" "$out/$mode.csv" 2>"$out/$mode.log" |
          ffmpeg -nostdin -y -v error -f rawvideo -pixel_format bgra -video_size 1280x552 -framerate 60 -i - \
          -filter_complex_threads 3 -filter_complex "[0:v]split[raw][pm];[pm]$(python3 Tests/alpha.py)split[a][b];color=c=0xFAEFD9:s=1280x552:r=60[light];color=c=0x272D45:s=1280x552:r=60[dark];[light][a]overlay=shortest=1:alpha=premultiplied:format=rgb[lo];[dark][b]overlay=shortest=1:alpha=premultiplied:format=rgb[hi];[lo][hi]vstack,format=yuv420p[out]" \
          -map '[raw]' -c:v ffv1 -level 3 -pix_fmt bgra -threads 3 "$work/$mode.mkv" \
          -map '[out]' -threads 3 -c:v libx264 -crf 13 -preset veryfast -movflags +faststart "$out/$mode.mp4" || { head -8 "$out/$mode.log";exit 1; }
        ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,nb_frames,duration -of csv "$out/$mode.mp4"
        cat "$out/$mode.log"
        python3 - "$out/$mode.csv" <<'PY'
import csv,statistics,sys
with open(sys.argv[1]) as f: rows=list(csv.DictReader(f))
print(' '.join(f"{r['frame']}/{r['tick']} {r['event']}" for r in rows if r['event']))
t=[float(r['elapsedMS']) for r in rows]
print('MS including readback',round(statistics.quantiles(t,n=100)[94],3),'p95',round(max(t),3),'max',[(i,round(v,2)) for i,v in enumerate(t) if v>1000/60])
PY
    done
} | tee "$out/验收.txt"
