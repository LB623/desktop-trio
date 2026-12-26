"""Compare actual app state to the firmware receiver and simulated LCD RAM."""
import csv
from pathlib import Path
import statistics
import subprocess
import sys

import numpy as np
from PIL import Image,ImageDraw,ImageFont
from alpha import premultiplied
from deskpreview import rooftop

out=Path(sys.argv[1])
def read(file):
    with (out/file).open() as src:
        return list(csv.DictReader(src))

mac=read('stage.csv')
lcd=read('display.csv')
data=np.fromfile(out/'display.bin',dtype='u1').reshape(-1,4,128)
bits=np.unpackbits(data[:,:,None,:],axis=2,bitorder='little').reshape(-1,32,128)
assert len(mac)==len(lcd)==len(bits)
assert np.array_equal(bits.sum(axis=(1,2)),[int(r['ink']) for r in lcd])
times=[float(r['renderMS']) for r in mac]
print(len(times),'Metal frames, p95 %.3f ms, peak %.3f ms'%(statistics.quantiles(times,n=100)[94],max(times)),
      'over',[(i,round(t,2)) for i,t in enumerate(times) if t>1000/60])

matched=0
for i,d in enumerate(lcd):
    assert int(d['frame'])==int(mac[i]['frame'])==i
    src=int(d['source'])
    if src<0 or d['ink']=='0':
        assert not bits[i].any() and int(d['flags'])&1
        continue
    s=mac[src]
    assert s['signal']=='true' and s['hidden']=='false' and int(d['sequence'])==src+1
    for key in ('scene','count','prop','owners','focus'):
        assert s[key]==d[key],(i,key,s,d)
    assert (s['seated']=='true')==bool(int(d['flags'])&8)
    if i-src<=5:
        assert s['pose']==d['pose'],(i,s,d)
        matched+=1
    else:
        assert s['take']=='pause' and 0<=int(d['pose'])-int(s['pose'])<=6
print('PASS',matched,'matched projections, including participants, prop ownership, focus and seat')

def first(rows,predicate):
    return next(i for i,row in enumerate(rows) if predicate(row))

def check(take,label,test):
    a=first(mac,lambda m:m['take']==take and test(m))
    b=first(lcd,lambda d:int(d['source'])>=0 and mac[int(d['source'])]['take']==take and test(d))
    assert 0<=b-a<=5,(label,a,b)
    print('MODELED',label,'Mac',a,'LCD',b,'difference',b-a,'video frames')

for take,label,scene,pose in [
    ('cards','deal',2,38),('cards','flip',3,33),('delivery','lift',14,1),
    ('delivery','sit',15,40),('delivery','leave',15,116),('away','two left',12,265),
    ('hatch','helmet',25,198),('hatch','crack',25,243),('cart','trolley',22,166)]:
    check(take,label,lambda r:int(r['scene'])==scene and int(r['pose'])>=pose)
check('hatch','button',lambda r:r['focus']=='2')
check('plane','flight',lambda r:r['prop']=='7')
pause=first(mac,lambda r:r['take']=='pause')
assert not bits[pause+150:pause+187].any()
assert bits[pause+194:pause+239].any(axis=(1,2)).all()
assert not bits[pause+248:pause+287].any()
assert bits[pause+294:].any(axis=(1,2)).all()
assert int(lcd[pause+194]['source'])>=pause+187
assert int(lcd[pause+294]['source'])>=pause+287
print('PASS no stale screen after timeout, new handshake, no poses during rest, current scene resumes')

cuts=[
    ('cards',38,316,'老焦的底牌，两边都藏不住'),
    ('delivery',54,364,'两人抬稳，阿溜再跳上来'),
    ('away',139,436,'大力走开，另外两人接着忙'),
    ('hatch',70,484,'按键点播，再按一下选蓝帽'),
    ('guest',5,275,'小满和她的萤火虫'),
    ('plane',26,312,'老焦的纸飞机飞向大力'),
    ('cart',33,371,'小车出场，这次轮到大力坐'),
    ('pause',0,340,'模拟断线、重连和收工'),
]
font=ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',32)
small=ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',22)
mono=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',19)
chassis=Image.new('RGB',(1280,348),'#141c33')
d=ImageDraw.Draw(chassis)
def bezel(x,y,r,color):
    a,b,c,e=x,y,1280-x,348-y
    d.polygon(((a+r,b),(c-r,b),(c,b+r),(c,e-r),(c-r,e),(a+r,e),(a,e-r),(a,b+r)),fill=color)
bezel(94,32,12,'#080f21')
bezel(94,26,12,'#49607b')
bezel(97,30,11,'#293956')
bezel(177,47,5,'#0c1429')
bezel(182,53,4,'#728060')
for x0 in [131,1149]:
    for y0 in [60,284]:
        for r,color in [(11,'#1b2844'),(8,'#7e90a8'),(5,'#415671')]:
            d.ellipse((x0-r,y0-r,x0+r,y0+r),fill=color)
        d.line((x0-4,y0+4,x0+4,y0-4),fill='#121e35',width=2)
d.text((192,326),'ESP32   /   128 × 32',font=mono,fill='#99b2d5',anchor='lm')
d.text((1088,326),'单色液晶屏模拟',font=small,fill='#b7c9e2',anchor='rm')
palette=np.array([[192,210,144],[26,44,45]],dtype='u1')
def panel(i,row):
    face=chassis.copy()
    d=ImageDraw.Draw(face)
    active=bool(bits[i].any())
    lit='#eb9b5b' if row['signal']=='false' else '#8af1cd' if active else '#697c96'
    d.rectangle((126,166,136,176),fill=lit)
    strip=Image.fromarray(palette[bits[i]]).resize((896,224),Image.Resampling.NEAREST)
    face.paste(strip,(192,62))
    return face

def frame(i):
    row=mac[i]
    part=next(j for j,cut in enumerate(cuts) if row['take']==cut[0])
    title=cuts[part][3]
    night=part>=3
    if row['take']=='pause':
        n=int(row['n'])
        title=('连接正常' if n<52 else '断开连接，Mac 继续演' if n<187 else
               '接回小屏，跟上当前动作' if n<240 else '收工，两边一起休息' if n<287 else '继续开工')
    bg=Image.new('RGB',(1280,900))
    bg.paste(rooftop(3 if night else 0,i),(0,0))
    bg.paste(panel(i,row),(0,552))
    d=ImageDraw.Draw(bg)
    fg='#ffefcf' if night else '#16284b'
    d.text((62,63),'Mac   /   0%d'%(part+1),anchor='lm',font=mono,fill=fg)
    d.text((640,63),title,anchor='mm',font=font,fill=fg)
    d.text((1215,63),'离屏联调',anchor='rm',font=small,fill=fg)
    return bg.tobytes()

# Set the 60 Hz time base explicitly before mixing MKV with raw frames.
keep='+'.join(f'between(n,{i+a},{i+b-1})' for name,a,b,_ in cuts
              for i in [first(mac,lambda m:m['take']==name)])
graph=(f'[1:v]{premultiplied}settb=1/60,setpts=N[fg];[0:v][fg]overlay=shortest=1:alpha=premultiplied:format=rgb,'
       'format=yuv420p,split=3[all][b][c];[b]setpts=2*N,fps=60:round=up[slow];'
       f"[c]select='{keep}',settb=1/60,setpts=N[film]")
targets=[('all','完整双屏',len(mac)),('slow','完整半速',len(mac)*2),('film','口袋工地',sum(b-a for _,a,b,_ in cuts))]
cmd=['ffmpeg','-nostdin','-n','-v','error','-f','rawvideo','-pixel_format','rgb24',
     '-video_size','1280x900','-framerate','60','-i','-','-threads','2','-i',str(out/'mac.mkv'),
     '-filter_complex_threads','3','-filter_complex',graph]
for stream,name,count in targets:
    cmd+=['-map','['+stream+']','-c:v','libx264','-threads','2','-crf','13','-preset','veryfast',
          '-movflags','+faststart',str(out/(name+'.mp4'))]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
    for i in range(len(mac)): proc.stdin.write(frame(i))
    proc.stdin.close()
    assert proc.wait()==0
for stream,name,count in targets:
    actual=subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0',
        '-show_entries','stream=nb_read_frames','-of','csv=p=0',out/(name+'.mp4')],text=True)
    assert int(actual)==count,(name,count,actual)
    print(name,count,'frames')
