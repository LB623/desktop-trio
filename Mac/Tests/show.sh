#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
app="$PWD/底下那仨.app"
res="$app/Contents/Resources"
out="${RESULTS:-$PWD/Review/过程/三人离屏}"
work="$(python3 ../tools/offscreen_review.py work dream-test)"
mkdir -p "$out"
echo "$work"
sources=()
for file in Player/*.swift; do
    if [[ "$file" != Player/main.swift && "$file" != Player/MacInputs.swift && "$file" != Player/MediaState.swift ]]; then sources+=("$file"); fi
done
swiftc -j 6 -swift-version 5 -O -parse-as-library "${sources[@]}" Tests/TrioTest.swift -o "$work/test"
{
    shasum -a 256 "$app"/Contents/MacOS/*
    "$work/test" "$res"
    for mode in "$@"; do
        echo "$mode"
        crop=404; width=612
        if [[ "$mode" == cards* || "$mode" == away* ]]; then crop=204; fi
        if [[ "$mode" != cards* && "$mode" != lift* && "$mode" != break* ]]; then width=844; fi
        /usr/bin/time -l "$work/test" "$res" "$mode" "$out/$mode.csv" 2>"$out/$mode.log" |
          ffmpeg -y -nostdin -v error -f rawvideo -pix_fmt bgra -s 844x404 -framerate 60 -i - \
            -filter_complex_threads 3 -filter_complex "[0:v]split[orig][pm];[pm]$(python3 Tests/alpha.py)split[a][b];color=c=0xFAEFD9:s=844x404:r=60[light];color=c=0x272D45:s=844x404:r=60[dark];[light][a]overlay=shortest=1:alpha=premultiplied:format=rgb,crop=$width:$crop:844-$width:404-$crop[lo];[dark][b]overlay=shortest=1:alpha=premultiplied:format=rgb,crop=$width:$crop:844-$width:404-$crop[hi];[lo][hi]vstack,format=yuv420p[out]" \
            -map '[orig]' -c:v ffv1 -level 3 -threads 3 "$work/$mode.mkv" \
            -map '[out]' -threads 3 -c:v libx264 -crf 13 -preset veryfast -movflags +faststart "$out/$mode.mp4" || { head -12 "$out/$mode.log"; exit 1; }
        ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,nb_frames,duration -of csv "$out/$mode.mp4"
    done
} | tee "$out/验收.txt"
