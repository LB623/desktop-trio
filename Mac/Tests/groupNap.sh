#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
app="$PWD/底下那仨.app/Contents"
out="$PWD/Review/过程/牌桌午睡"
work="$(python3 ../tools/offscreen_review.py work group-nap)"
mkdir -p "$out"
echo "$work"
sources=()
for file in Player/*.swift; do
    case "$file" in
        Player/main.swift|Player/MacInputs.swift|Player/MediaState.swift) continue ;;
    esac
    sources+=("$file")
done
swiftc -j 6 -swift-version 5 -O -parse-as-library "${sources[@]}" Tests/GroupNap.swift -o "$work/check"
{
    shasum -a 256 "$app"/MacOS/* "$app"/Resources/Dreams/poses.bin Player/Theatre.swift Player/Rehearsal.swift
    "$work/check" "$app/Resources"
    for speed in 1 2; do
        if [[ $speed == 1 ]]; then file=nap; else file=naphalf; fi
        "$work/check" "$app/Resources" "$speed" "$out/$file.csv" |
            ffmpeg -y -nostdin -v error -f rawvideo -pix_fmt bgra -s 844x404 -framerate 60 -i - \
            -filter_complex_threads 3 -filter_complex "[0:v]$(python3 Tests/alpha.py)crop=612:404:232:0,split=2[a][b];color=c=0xFAEFD9:s=612x404:r=60[light];color=c=0x272D45:s=612x404:r=60[dark];[light][a]overlay=shortest=1:alpha=premultiplied:format=rgb[lo];[dark][b]overlay=shortest=1:alpha=premultiplied:format=rgb[hi];[lo][hi]vstack,format=yuv420p[out]" \
            -map '[out]' -threads 3 -c:v libx264 -preset veryfast -crf 13 -movflags +faststart "$out/$file.mp4"
        ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,nb_frames,duration -of csv "$out/$file.mp4"
    done
    python3 - "$out" <<'PY'
import csv,sys,statistics
from pathlib import Path
def rows(key):
    with (Path(sys.argv[1])/f"{key}.csv").open() as stream:
        data=list(csv.DictReader(stream))
    timing=sorted(float(d["ms"]) for d in data)
    print(f'{key} offscreen render median {statistics.median(timing):.3f}ms p95 {timing[int(.95*len(data))]:.3f}ms')
    return data
a,b=rows("nap"),rows("naphalf")
assert len(a)==546 and len(b)==1092
for x,y in zip(a,b[::2]):
    for k in ("beat","i","dali","aliu","laojiao","clouds","hit"):
        assert x[k]==y[k],(x["frame"],k,x[k],y[k])
print("PASS 546 normal and 1092 half-speed frames, synchronized poses, input, clouds and undamaged transparent margins")
PY
} 2>&1 | tee "$out/验收.txt"
