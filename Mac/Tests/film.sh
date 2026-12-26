#!/bin/bash
# Usage: bash Tests/film.sh [app-or-resource-directory] [basic boost night dream pull pullhalf ...]
set -euo pipefail
cd "$(dirname "$0")/.."
app="${1:-$PWD/底下那仨.app}"
if [[ $# -gt 0 ]]; then shift; fi
res="$app/Contents/Resources"
if [[ -f "$app/roster.json" ]]; then res="$app"; fi
out="${RESULTS:-$PWD/Review/过程/摸鱼离屏}"
work="$(python3 ../tools/offscreen_review.py work dream-film)"
mkdir -p "$out"
echo "Transparent FFV1 and test executable retained in $work"
sources=()
for file in Player/*.swift; do
    if [[ "$file" != Player/main.swift && "$file" != Player/MacInputs.swift && "$file" != Player/MediaState.swift ]]; then sources+=("$file"); fi
done
swiftc -j 6 -parse-as-library -swift-version 5 -O "${sources[@]}" Tests/DreamFilm.swift -o "$work/film"
if [[ $# -eq 0 ]]; then set -- basic boost night dream basichalf boosthalf nighthalf dreamhalf; fi
{
    echo "Read-only resources $res"
    if [[ " $* " == *" pull"* ]]; then
        echo "Lossless BGRA 60 Hz in $work"
    else
        echo "Lossless BGRA 864x348 60 Hz in $work"
    fi
    if [[ -f "$app/Contents/MacOS/VisitLive" ]]; then shasum -a 256 "$app/Contents/MacOS/VisitLive"; fi
    echo 'Cue times below are zero-based output / logical frames. Half speed repeats each logic frame twice.'
    for mode in "$@"; do
        case "$mode" in
            basic|boost|night|dream|basichalf|boosthalf|nighthalf|dreamhalf|pull|pullhalf) ;;
            *) echo "Unknown mode $mode" >&2; exit 1 ;;
        esac
        echo "$mode"
        size=864x348
        if [[ "$mode" == pull* ]]; then
            size=1152x348
            echo "Pull travel included in 3 x 384 px crops, BGRA $size"
        fi
        /usr/bin/time -l "$work/film" "$res" "$mode" "$out/$mode.csv" 2>"$out/$mode.log" |
          ffmpeg -nostdin -y -v error -f rawvideo -pixel_format bgra -video_size "$size" -framerate 60 -i - \
            -filter_complex_threads 2 -filter_complex "[0:v]split[raw][pm];[pm]$(python3 Tests/alpha.py)split[a][b];color=c=0xFAEFD9:s=$size:r=60[light];color=c=0x272D45:s=$size:r=60[dark];[light][a]overlay=shortest=1:alpha=premultiplied:format=rgb[lo];[dark][b]overlay=shortest=1:alpha=premultiplied:format=rgb[hi];[lo][hi]vstack,format=yuv420p[out]" \
            -map '[raw]' -c:v ffv1 -level 3 -pix_fmt bgra -threads 3 "$work/$mode.mkv" \
            -map '[out]' -threads 3 -c:v libx264 -crf 13 -preset veryfast -movflags +faststart "$out/$mode.mp4" || {
                head -20 "$out/$mode.log"
                exit 1
            }
        ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,pix_fmt,nb_frames,duration -of csv "$out/$mode.mp4"
        python3 - "$out/$mode.csv" "$mode" <<'PY'
import csv,statistics,sys
mode=sys.argv[2]
with open(sys.argv[1]) as f: rows=list(csv.DictReader(f))
factor=2 if mode.endswith('half') else 1
assert len(rows)==(636 if mode.startswith('dream') else 348)*factor
assert all(int(r['logical'])==i//factor and int(r['edgeInk'])==0 for i,r in enumerate(rows))
print('Cues',', '.join(r['frame']+'/'+r['logical']+' '+r['event'] for r in rows if r['event']))
for which,selected in [('all',rows),('logic',rows[::factor])]:
    if which=='logic' and factor==1:continue
    ms=[float(r['elapsedMS']) for r in selected]
    print('%s %s, three stages incl. Metal wait and readback, %d frames, mean %.3f ms, p95 %.3f ms, max %.3f ms, >16.67 ms %d' %
           (mode,which,len(ms),statistics.mean(ms),statistics.quantiles(ms,n=100)[94],max(ms),sum(t>1000/60 for t in ms)))
print('Over-budget frames',[(r['frame'],round(float(r['elapsedMS']),2)) for r in rows if float(r['elapsedMS'])>1000/60])
PY
    done
} | tee "$out/验收.txt"
