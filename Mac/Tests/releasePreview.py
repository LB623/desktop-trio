"""Cut an original-speed tour from the app's offscreen RGBA and LCD recordings."""
import csv
import hashlib
from pathlib import Path
import plistlib
import subprocess
import sys

import numpy as np
from PIL import Image,ImageDraw,ImageFont

from alpha import premultiplied
from deskpreview import rooftop

mac=Path(__file__).resolve().parents[1]
review=mac/'Review/过程'
contents=mac/'底下那仨.app/Contents'
digest=hashlib.sha256((contents/'MacOS/VisitLive').read_bytes()).hexdigest()
version=plistlib.loads((contents/'Info.plist').read_bytes())['CFBundleShortVersionString']
out=Path(subprocess.check_output(['python3','../tools/offscreen_review.py','work','tour'],
                                cwd=mac,text=True).strip())
print(out,flush=True)

def studio(log):
    lines=log.read_text().splitlines()
    assert lines[1].split()[0]==digest,log
    return Path(lines[0])

desk=studio(review/'上班离屏/验收.txt')
flight=studio(review/'串门离屏/验收.txt')
hatch=Path(sys.argv[1])
show=studio(hatch/'record.log')
board=Path(sys.argv[2])
assert (board/'inputs.sha256').read_text().split()[0]==digest
with (hatch/'hatch-laojiao.csv').open() as stream:
    start=next(int(r['frame']) for r in csv.DictReader(stream) if r['beat']=='hatch')-8
with (board/'stage.csv').open() as stream:
    cart=next(int(r['frame']) for r in csv.DictReader(stream) if r['take']=='cart')
ram=np.fromfile(board/'display.bin',dtype='u1').reshape(-1,4,128)
bits=np.unpackbits(ram[:,:,None,:],axis=2,bitorder='little').reshape(-1,32,128)
colour=np.array([[192,210,144],[26,44,45]],dtype='u1')

clips=[
    (board/'mac.mkv',45,270,'工头来了，快收牌','把鼠标移到牌桌旁，留意老焦的手'),
    (desk/'drag.mkv',0,260,'你拎走一个，另外两个接着玩','各自活动时，按住工友就能拖走他'),
    (flight/'intercept.mkv',34,510,'谁截走了老焦的纸飞机？','三人站齐，阿溜在中间。选「隔空串门」里的「阿溜半路截胡」'),
    (show/'hatch-laojiao.mkv',start,420,'这只雏鸟跟谁学的？','点播「今天谁带娃」，蛋弹起时点老焦'),
    (desk/'guest.mkv',300,270,'小满跟着大家一起加班','叫小满上场，在「小满换装」里选「星灯夜班」'),
    (desk/'guest.mkv',570,295,'一只萤火虫，够照亮一群人','双击小满，趁她刚捧起萤火虫再点一次'),
    (board/'mac.mkv',cart+26,364,'这辆小车，开进了小屏','试送一箱  ·  ESP32 128 × 32 液晶屏模拟'),
    (desk/'guest.mkv',1110,450,'收拾好工具，换个梦','全员午睡后，点一下小满的梦泡'),
]
assert all(p.is_file() for p,*_ in clips)
chinese='/System/Library/Fonts/STHeiti Medium.ttc'
headline=ImageFont.truetype(chinese,38)
caption=ImageFont.truetype(chinese,25)
title=ImageFont.truetype(chinese,31)
counter=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',22)
length=sum(c[2] for c in clips)

def frame(i,n,t):
    _,a,count,phrase,hint=clips[i]
    image=Image.new('RGB',(1280,720),'#151b32')
    evening=i>=5 or (i==4 and n>=93)
    sky=rooftop(3 if evening else 0,t)
    if i==4 and 69<n<117:
        sky=Image.blend(rooftop(0,t),rooftop(3,t),(n-69)/48)
    image.paste(sky)
    d=ImageDraw.Draw(image)
    ink='#fff1ca' if evening else '#172849'
    d.text((54,58),'底下那仨',anchor='lm',font=title,fill=ink)
    d.text((194,59),' / '+version,anchor='lm',font=counter,fill=ink)
    d.text((1222,58),f'{i+1:02} / {len(clips):02}',anchor='rm',font=counter,fill=ink)
    d.rectangle((0,552,1279,555),fill='#35334b')
    d.rectangle((0,552,round(1280*t/(length-1)),555),fill='#ffc258')
    for j,c in enumerate(['#ffc14a','#64baff','#ff7763']):
        x=53+13*j
        d.rectangle((x,599,x+8,617),fill=c)
    d.text((112,608),phrase,font=headline,fill='#fff4d7',anchor='lm',stroke_width=1)
    d.text((112,668),hint,font=caption,fill='#becce3',anchor='lm')
    if i==6:
        d.rectangle((697,566,1222,707),fill='#38425a')
        d.rectangle((700,569,1219,704),fill='#090f1f')
        image.paste(Image.fromarray(colour[bits[a+n]]).resize((512,128),Image.Resampling.NEAREST),(704,573))
    return image.tobytes()

target=out/'底下那仨.mp4'
cmd=['ffmpeg','-nostdin','-n','-v','error','-f','rawvideo','-pixel_format','rgb24',
     '-video_size','1280x720','-framerate','60','-i','-']
graph=''
for k,(path,a,count,phrase,hint) in enumerate(clips,1):
    cmd+=['-threads','1','-i',str(path)]
    crop=',pad=1280:552:102:106:color=black@0' if path.parent==show else ''
    graph+=f'[{k}:v]trim=start_frame={a}:end_frame={a+count},settb=1/60,setpts=N,format=bgra{crop}[v{k}];'
graph+=''.join(f'[v{i+1}]' for i in range(len(clips)))
graph+=f'concat=n={len(clips)}:v=1:a=0,{premultiplied}settb=1/60,setpts=N[cast];'
graph+='[0:v][cast]overlay=shortest=1:alpha=premultiplied:format=rgb,format=yuv420p'
cmd+=['-filter_complex_threads','2','-filter_complex',graph,'-an','-c:v','libx264',
      '-threads','3','-crf','14','-preset','fast','-movflags','+faststart',str(target)]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as process:
    t=0
    for i,clip in enumerate(clips):
        print(t,clip[3],flush=True)
        for n in range(clip[2]):
            process.stdin.write(frame(i,n,t))
            t+=1
    process.stdin.close()
    assert process.wait()==0
actual=subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0',
    '-show_entries','stream=nb_read_frames','-of','csv=p=0',target],text=True)
assert int(actual)==length
print('PASS',length,'frames',digest,target)
