#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
app="$PWD/底下那仨.app/Contents"
out="${RESULTS:-$PWD/Review/过程/上班离屏}"
work="$(python3 ../tools/offscreen_review.py work desk-film)"
mkdir -p "$out"
src=()
for f in Player/*.swift; do
    case "$f" in
        Player/main.swift|Player/MacInputs.swift|Player/MediaState.swift) continue;;
    esac
    src+=("$f")
done
swiftc -j 6 -O -swift-version 5 -parse-as-library "${src[@]}" Tests/{Surface,DeskFilm,GuestFilm}.swift -o "$work/play"
if [ "$#" -eq 0 ]; then
    set -- typing cinema power heat table drag
fi
{
    echo "$work"
    shasum -a 256 "$app/MacOS/VisitLive"
    shasum -a 256 "${src[@]}" Tests/{Surface,DeskFilm,GuestFilm}.swift > "$out/离屏源码.sha256"
    for mode in "$@"; do
        echo "$mode"
        "$work/play" "$app/Resources" "$mode" "$out/$mode.csv" 2>"$out/$mode.log" |
          ffmpeg -nostdin -n -v error -f rawvideo -pixel_format bgra -video_size 1280x552 -framerate 60 -i - \
            -filter_complex_threads 3 -filter_complex "[0:v]split[raw][pm];[pm]$(python3 Tests/alpha.py)split[a][b];color=c=0xFAEFD9:s=1280x552:r=60[light];color=c=0x272D45:s=1280x552:r=60[dark];[light][a]overlay=shortest=1:alpha=premultiplied:format=rgb[lo];[dark][b]overlay=shortest=1:alpha=premultiplied:format=rgb[hi];[lo][hi]vstack,format=yuv420p,split[normal][repeat];[repeat]setpts=2*N,fps=60:round=up[slow]" \
            -map '[raw]' -c:v ffv1 -level 3 -pix_fmt bgra -threads 3 "$work/$mode.mkv" \
            -map '[normal]' -threads 3 -c:v libx264 -crf 13 -preset veryfast -movflags +faststart "$out/$mode.mp4" \
            -map '[slow]' -threads 3 -c:v libx264 -crf 13 -preset veryfast -movflags +faststart "$out/${mode}half.mp4" || { head -8 "$out/$mode.log";exit 1; }
        cat "$out/$mode.log"
        python3 - "$out" "$mode" <<'PY'
import csv,statistics,sys,json,subprocess
from pathlib import Path
out=Path(sys.argv[1])
mode=sys.argv[2]
with (out/(mode+'.csv')).open() as f: rows=list(csv.DictReader(f))
print(' '.join(f"{r['tick']} {r['event']}" for r in rows if r['event'] and r['event']!='key'))
for k,label in [('elapsedMS','scene + Metal readback'),('blendMS','composition')]:
    t=[float(r[k]) for r in rows]
    print('ms',label,'p50',round(statistics.median(t),3),'p95',round(statistics.quantiles(t,n=100)[94],3),'max',round(max(t),3),'over 16.667 ms',[(i,round(v,2)) for i,v in enumerate(t) if v>1000/60])
for suffix,repeat in [('',1),('half',2)]:
    movie=out/(mode+suffix+'.mp4')
    data=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=width,height,r_frame_rate,nb_frames,duration','-of','json',str(movie)]))['streams'][0]
    assert (data['width'],data['height'],data['r_frame_rate'])==(1280,1104,'60/1'),data
    assert int(data['nb_frames'])==len(rows)*repeat,(data,len(rows)*repeat)
    print(movie.name,data)
PY
    done
} | tee "$out/验收.txt"
