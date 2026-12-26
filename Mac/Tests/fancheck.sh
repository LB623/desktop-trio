#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
app="$PWD/底下那仨.app/Contents"
out="${RESULTS:-$PWD/Review/过程/扇风让位}"
work="$(python3 ../tools/offscreen_review.py work fan-check)"
mkdir -p "$out"
src=()
for f in Player/*.swift; do
    case "$f" in
        Player/main.swift|Player/MacInputs.swift|Player/MediaState.swift) continue;;
    esac
    src+=("$f")
done
swiftc -O -swift-version 5 -parse-as-library "${src[@]}" Tests/FanCheck.swift -o "$work/play"
if [ "$#" -eq 0 ]; then
    set -- double right left snack compact cups
fi
{
    echo "$work"
    shasum -a 256 "$app/MacOS/VisitLive"
    shasum -a 256 "${src[@]}" Tests/FanCheck.swift > "$out/离屏源码.sha256"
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
action=[r for r in rows if r['beat']=='interlude']
for pair in ['gap01','gap12']:
    values=[(int(r[pair]),int(r['frame'])) for r in action]
    print(pair,'min separation in px and frame',min(values),'touching/overlap frames',sum(gap<=0 for gap,n in values))
spacing=108 if mode in ('compact','cups') else 144
mid=[r for r in action if any(r[k+'_pose'].startswith(('heat:','cinema:','coffee:')) for k in ['dali','aliu','laojiao'])]
assert len(mid)>=222 and len(action)-len(mid)==62
for pair in ['gap01','gap12']:
    print(pair,'minimum separation while acting px and frame',min((int(r[pair]),int(r['frame'])) for r in mid))
for i,actor in enumerate(['dali','aliu','laojiao']):
    target=205-(2-i)*spacing
    drift=max(abs(float(r[actor+'_pivot'])-target) for r in mid)
    print(actor,'target origin pt',target,'max pivot deviation pt',round(drift,3))
    assert drift<=1.5
    for phase in ['hopBack','hopForward']:
        block=[r for r in action if r[actor+'_pose'].startswith(phase+':')]
        if not block:continue
        points=[(int(r['frame']),float(r[actor+'_pivot']),int(r[actor+'_heel']),int(r[actor+'_toe']),int(r[actor+'_bottom'])) for r in block]
        ground=max(p[-1] for p in points)
        planted=[(p[0],q[0],round(q[1]-p[1],2)) for p,q in zip(points,points[1:]) if min(p[-1],q[-1])>=ground-1 and abs(q[1]-p[1])>.75]
        print(actor,phase,'frame/pivot/heel/toe/bottom from',points[0],'to',points[-1],'lift px',ground-min(p[-1] for p in points),'pivot shift while pushing off',planted,'heel x before and after',[(p[2],q[2]) for p,q in zip(points,points[1:]) if (p[0],q[0],round(q[1]-p[1],2)) in planted])
for suffix,repeat in [('',1),('half',2)]:
    movie=out/(mode+suffix+'.mp4')
    data=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=width,height,r_frame_rate,nb_frames,duration','-of','json',str(movie)]))['streams'][0]
    assert (data['width'],data['height'],data['r_frame_rate'])==(1280,1104,'60/1'),data
    assert int(data['nb_frames'])==len(rows)*repeat,(data,len(rows)*repeat)
    print(movie.name,data)
PY
    done
} | tee "$out/验收.txt"
if grep -q "^CHECK" "$out/验收.txt"; then exit 1; fi
