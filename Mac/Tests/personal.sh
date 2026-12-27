#!/bin/bash
# Isolated SpriteKit/Metal exercise. Only the resource directory of the app is opened.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"
app="${1:-$root/底下那仨.app}"
res="$(cd "$app/Contents/Resources" && pwd)"
out="$root/Review/过程/单人回归"
work="$(python3 ../tools/offscreen_review.py work trio-personal)"
mkdir -p "$out"
sources=()
for file in Player/*.swift; do
    if [[ "$file" != Player/main.swift && "$file" != Player/MacInputs.swift && "$file" != Player/MediaState.swift ]]; then sources+=("$file"); fi
done
swiftc -j 6 -swift-version 5 -O -parse-as-library "${sources[@]}" \
  Tests/InteractionTests.swift Tests/{TapTests,FacingTests,Paused}.swift Tests/PersonalChecks.swift -o "$work/personal"
{
    shasum -a 256 "$app"/Contents/MacOS/VisitLive
    echo "Read-only assets $res"
    echo "Personal test executable retained in $work/personal"
    "$work/personal" "$res" "$out"
    for rate in normal half; do
        "$work/personal" "$res" "$out" "$rate" |
          ffmpeg -nostdin -y -v error -f rawvideo -pixel_format bgra -video_size 768x204 -framerate 60 -i - \
            -filter_complex_threads 2 -filter_complex "[0:v]$(python3 Tests/alpha.py)split=2[a][b];color=c=0xffefd6:s=768x204:r=60[light];color=c=0x263247:s=768x204:r=60[dark];[light][a]overlay=shortest=1:alpha=premultiplied:format=rgb[lo];[dark][b]overlay=shortest=1:alpha=premultiplied:format=rgb[hi];[lo][hi]vstack,format=yuv420p[out]" \
            -map '[out]' -threads 3 -c:v libx264 -crf 13 -preset veryfast -movflags +faststart "$out/$rate.mp4"
        ffprobe -v error -select_streams v:0 -show_entries stream=width,height,r_frame_rate,nb_frames,duration -of csv "$out/$rate.mp4"
        scale=1
        if [[ "$rate" == half ]]; then scale=2; fi
        ffmpeg -nostdin -y -v error -i "$out/$rate.mp4" \
            -vf "select='eq(n,0)+eq(n,26*$scale)+eq(n,306*$scale)+eq(n,424*$scale)+eq(n,482*$scale)+eq(n,576*$scale)',tile=2x3" \
            -frames:v 1 "$out/$rate.png"
    done
    python3 - "$out" <<'PY'
import csv, statistics, sys
from pathlib import Path
for rate in ['normal','half']:
    rows=list(csv.DictReader((Path(sys.argv[1])/(rate+'.csv')).open()))
    samples=[float(r['elapsedMS']) for r in rows]
    assert len(rows)==(660 if rate=='normal' else 1320)
    for name in ('dali','aliu','laojiao'):
        motions={r[name+'_motion'] for r in rows}
        assert {'turn','tapHead','tapBody','tapBoot','tapFarBoot'}<=motions
        assert {r[name+'_left'] for r in rows}=={'false','true'}
        assert any(r[name+'_glint']=='true' for r in rows)
    assert any(r['dali_motion']=='swing' and r['aliu_motion']=='yawn' and r['laojiao_motion']=='watch' for r in rows)
    print('%s %d callbacks for 3 stages including Metal readback, mean %.2f ms, p95 %.2f ms, peak %.2f ms, >16.67 ms %d' %
          (rate,len(rows),statistics.mean(samples),statistics.quantiles(samples,n=100)[94],max(samples),sum(t>1000/60 for t in samples)))
    print('Over-budget frames',[(i,round(t,2)) for i,t in enumerate(samples) if t>1000/60])
PY
} | tee "$out/results.txt"
