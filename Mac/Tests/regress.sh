#!/bin/bash
# Run the previous release's offscreen checks. Never load the application
# entry point, a window, the system pointer or the desktop event listeners.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
unset RESULTS DALI_PULL_FRAME
app="$PWD/底下那仨·偷看你上班.app"
bin="$app/Contents/MacOS/VisitLive"
res="$app/Contents/Resources"
codesign --verify --deep --strict "$app"
test -f "$bin"
python3 -c 'import PIL, numpy'
work="$(python3 ../tools/offscreen_review.py work visit-regress)"
logs=Review/过程/原功能回归
# Keep earlier measurements if a rebuild is tested again.
for item in 原功能回归 摸鱼离屏 牌桌午睡 拖起中断 单人回归 三人离屏 桌面联动 信号验收.txt; do
    if [[ -e "Review/过程/$item" ]]; then
        previous="Review/过程/旧回归/${work##*/}"
        mkdir -p "$previous"
        mv "Review/过程/$item" "$previous/"
    fi
done
mkdir -p "$logs" Review/过程/桌面联动
echo "$work" | tee "$logs/工作目录.txt"
shasum -a 256 "$bin" Player/*.swift > "$logs/输入.sha256"
python3 - "$res" <<'PY' | tee "$logs/逐帧素材校验.txt"
import json,sys,zlib,numpy as np
from pathlib import Path
res=Path(sys.argv[1])
for path in [res/'Dreams',*sorted((res/'Toys').glob('*/Pickup')),*sorted((res/'Toys').glob('*'))]:
    data=(path/'poses.bin').read_bytes()
    index=json.loads((path/'index.json').read_text())
    for offset,size,w,h in index:
        start=offset+size
        raw=zlib.decompress(data[offset:start],wbits=-15)
        assert len(raw)==w*h*4
        mask=np.packbits(np.frombuffer(raw,dtype=np.uint8)[3::4]>=16,bitorder='little').tobytes()
        assert data[start:start+len(mask)]==mask,(path,offset)
    if path.name=='Pickup':
        count=0
        for track in json.loads((path/'tracks.json').read_text()).values():
            for row in track:
                assert len(row['steps'])==8
                count+=1
                for frame in row['steps']:
                    for p in frame['parts']:
                        _,_,w,h=index[p['id']]
                        assert -48<=p['x']<=224-w and -128<=p['y']<=203-h,(path,p)
        print(path.parent.name,count,'interruptible source frames,',8*count,'pickup poses in bounds')
    print('PASS',path.relative_to(res),len(index),'sprites, alpha and mask')
PY
bash Tests/dreamcheck.sh
bash Tests/film.sh "$app" | tee "$logs/个人影片.log"

# Reuse the exact same DreamFilm executable as the eight personal recordings.
# A separate FFV1 directory preserves each of the three interruption points.
film="$(sed -n '1s/^Transparent FFV1 and test executable retained in //p' "$logs/个人影片.log")/film"
test -x "$film"
for tick in 85 102 151; do
    out=Review/过程/拖起中断
    if [[ $tick != 85 ]]; then out="$out/$tick"; fi
    mkdir -p "$out" "$work/$tick"
    {
        shasum -a 256 "$bin"
        echo "Lossless BGRA 60 Hz in $work/$tick"
        for mode in pull pullhalf; do
            echo "$mode"
            DALI_PULL_FRAME="$tick" /usr/bin/time -l "$film" "$res" "$mode" "$out/$mode.csv" 2>"$out/$mode.log" |
              ffmpeg -nostdin -v error -f rawvideo -pixel_format bgra -video_size 1152x348 -framerate 60 -i - \
                -filter_complex_threads 2 -filter_complex '[0:v]split=3[raw][a][b];color=c=0xFAEFD9:s=1152x348:r=60[light];color=c=0x272D45:s=1152x348:r=60[dark];[light][a]overlay=shortest=1:alpha=premultiplied:format=rgb[lo];[dark][b]overlay=shortest=1:alpha=premultiplied:format=rgb[hi];[lo][hi]vstack,format=yuv420p[out]' \
                -map '[raw]' -c:v ffv1 -level 3 -pix_fmt bgra -threads 3 "$work/$tick/$mode.mkv" \
                -map '[out]' -threads 3 -c:v libx264 -crf 13 -preset veryfast -movflags +faststart "$out/$mode.mp4" || {
                    head -20 "$out/$mode.log"
                    exit 1
                }
            python3 - "$out/$mode.csv" "$mode" "$tick" <<'PY'
import csv,statistics,sys
with open(sys.argv[1]) as stream: rows=list(csv.DictReader(stream))
factor=2 if sys.argv[2]=='pullhalf' else 1
assert len(rows)==348*factor
assert all(int(r['logical'])==i//factor and int(r['edgeInk'])==0 for i,r in enumerate(rows))
assert 'pull-dali-i'+sys.argv[3]+'-' in rows[factor*(24+int(sys.argv[3]))]['event']
print('Cues',', '.join(row['frame']+'/'+row['logical']+' '+row['event'] for row in rows if row['event']))
ms=[float(row['elapsedMS']) for row in rows]
print(len(ms),'frames, p95 %.3f ms, max %.3f ms'%(statistics.quantiles(ms,n=100)[94],max(ms)))
print('Over-budget frames',[(i,m) for i,m in enumerate(ms) if m>1000/60])
PY
        done
    } | tee "$out/验收.txt"
done

bash Tests/groupNap.sh
bash Tests/personal.sh "$app"

# One TrioTest build covers the table, moving crates and synthetic desktop cues.
modes=()
for kind in cards lift away break hammer gentle fan parcel delivery evict cart haul stow; do
    modes+=("$kind" "${kind}half")
done
RESULTS="$work/combined" bash Tests/show.sh "${modes[@]}" | tee "$logs/三人影片.log"
theatre="$(head -1 "$logs/三人影片.log")"
mkdir -p Review/过程/三人离屏
for mode in "${modes[@]}"; do
    case "$mode" in
        cards*|lift*|away*|break*) out=Review/过程/三人离屏 ;;
        *) out=Review/过程/桌面联动 ;;
    esac
    mv "$work/combined/$mode".{csv,log,mp4} "$out/"
done
awk '/^hammer$/{exit} {print}' "$work/combined/验收.txt" > Review/过程/三人离屏/验收.txt
awk '/^hammer$/{linked=1} /^cards$/{table=1} !table || linked' "$work/combined/验收.txt" > Review/过程/桌面联动/验收.txt
python3 Tests/validate.py | tee Review/过程/三人离屏/校验.txt
python3 Tests/linked.py | tee Review/过程/桌面联动/校验.txt
bash Tests/replayStow.sh "$theatre"
bash Tests/contact.sh
bash Tests/signals.sh
shasum -a 256 -c "$logs/输入.sha256"
codesign --verify --deep --strict "$app"
python3 - <<'PY' | tee "$logs/汇总.txt"
import csv,json,statistics,subprocess
from pathlib import Path
allms=[]
for folder,clips,total in [('摸鱼离屏',8,5040),('拖起中断',6,3132),('牌桌午睡',2,1638),
                           ('单人回归',2,1980),('三人离屏',8,12528),('桌面联动',18,13092)]:
    samples=[]
    movies=sorted((Path('Review/过程')/folder).rglob('*.mp4'))
    assert len(movies)==clips,(folder,movies)
    for movie in movies:
        with movie.with_suffix('.csv').open() as stream:
            frames=[float(row.get('elapsedMS') or row.get('ms') or row.get('renderMS')) for row in csv.DictReader(stream)]
        meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0',
             '-show_entries','stream=r_frame_rate,nb_frames','-of','json',str(movie)]))['streams'][0]
        assert meta['r_frame_rate']=='60/1' and int(meta['nb_frames'])==len(frames),(movie,meta,len(frames))
        for i,t in enumerate(frames):
            if t>1000/60: print('OVER',movie,i,t)
        samples.extend(frames)
    assert len(samples)==total,(folder,total,len(samples))
    print(folder,clips,'clips',len(samples),'frames, p95 %.3f ms, max %.3f ms, >16.67 ms %d' %
        (statistics.quantiles(samples,n=100)[94],max(samples),sum(t>1000/60 for t in samples)))
    allms.extend(samples)
print('PASS 44 clips',len(allms),'frames matched, max %.3f ms, >16.67 ms %d'%(max(allms),sum(t>1000/60 for t in allms)))
PY
