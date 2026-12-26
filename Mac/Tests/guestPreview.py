"""Compose a 26-second introduction from the live offscreen guest recording."""
import csv
from pathlib import Path
import subprocess
import sys

from PIL import Image,ImageDraw,ImageFont
from alpha import premultiplied
from deskpreview import rooftop

out=Path(sys.argv[1])
studio=Path((out/'验收.txt').read_text().splitlines()[0])
with (out/'guest.csv').open() as source:
    rows=list(csv.DictReader(source))
assert len(rows)==1560 and all(int(row['frame'])==i for i,row in enumerate(rows))
assert sum(r['transition']=='true' for r in rows)==9
assert rows[-1]['dream']=='dali' and rows[-1]['table'].startswith('nap-')
assert [r['event'] for r in rows if r['scene']=='dream' and r['event']]==['nap','swap','arrive']

captions={
    'guest':'小满来了，带着一只萤火虫',
    'shift':'从白班忙到夜班',
    'lamp':'双击小满，起手时再点一次',
    'pull':'拎走小满，牌局照旧',
    'dream':'点一下小满的梦泡，和大力换个梦',
}
font=ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',32)
mono=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',20)

def background(i,row):
    scene=row['scene']
    part=list(captions).index(scene)
    tick=int(row['tick'])
    night=part>=2 or (scene=='shift' and tick>=93)
    im=rooftop(3 if night else 0,i)
    if scene=='shift' and 69<tick<117:
        im=Image.blend(rooftop(0,i),rooftop(3,i),(tick-69)/48)
    draw=ImageDraw.Draw(im)
    color='#fff5da' if night else '#162748'
    draw.text((640,65),captions[scene],anchor='mm',font=font,fill=color)
    draw.text((60,65),f'0{part+1} / 05',anchor='lm',font=mono,fill=color)
    for j in range(5):
        x=1088+27*j
        draw.rectangle((x,60,x+18,68),fill=(color if j<=part else '#7384a3'))
    return im.tobytes()

target=out/'小满入队.mp4'
cmd=['ffmpeg','-nostdin','-n','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s','1280x552',
     '-framerate','60','-i','-','-threads','2','-i',str(studio/'guest.mkv'),
     '-filter_complex_threads','2','-filter_complex',
     f'[1:v]{premultiplied}settb=1/60,setpts=N[fg];[0:v][fg]overlay=shortest=1:alpha=premultiplied:format=rgb,format=yuv420p',
     '-an','-c:v','libx264','-crf','13','-threads','3','-preset','fast','-movflags','+faststart',str(target)]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as process:
    for i,row in enumerate(rows):
        process.stdin.write(background(i,row))
    process.stdin.close()
    assert process.wait()==0
count=subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0',
                               '-show_entries','stream=nb_read_frames','-of','csv=p=0',target],text=True)
assert int(count)==len(rows),count
print(target)
