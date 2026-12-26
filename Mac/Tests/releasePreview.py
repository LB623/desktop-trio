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

office,visits,hatch,board,sparks,crew,lantern=map(Path,sys.argv[1:])
desk=studio(office/'验收.txt')
flight=studio(visits/'验收.txt')
show=studio(hatch/'record.log')
for path in (board,sparks,crew,lantern):
    assert (path/'inputs.sha256').read_text().split()[0]==digest


def take(file,key,length):
    with file.open() as stream:
        ids=[i for i,r in enumerate(csv.DictReader(stream)) if r['take']==key]
    assert len(ids)>=length and ids==list(range(ids[0],ids[0]+len(ids)))
    return ids[0]


team=take(crew/'crew.csv','team',280)
caps=take(sparks/'on.csv','caps',258)
crowd=take(lantern/'light.csv','crowd',538)
with (hatch/'hatch-laojiao.csv').open() as stream:
    start=next(int(r['frame']) for r in csv.DictReader(stream) if r['beat']=='hatch')-8
with (board/'stage.csv').open() as stream:
    cart=next(int(r['frame']) for r in csv.DictReader(stream) if r['take']=='cart')
ram=np.fromfile(board/'display.bin',dtype='u1').reshape(-1,4,128)
bits=np.unpackbits(ram[:,:,None,:],axis=2,bitorder='little').reshape(-1,32,128)
colour=np.array([[192,210,144],[26,44,45]],dtype='u1')

clips=[
    (desk/'typing.mkv',0,250,'你敲键盘，他们也开始忙','连续打字，看到阿溜亮出键盘就点一下，留意红键'),
    (board/'mac.mkv',45,270,'工头来了，快收牌','把鼠标移到牌桌旁，留意老焦的手'),
    (desk/'drag.mkv',0,260,'你拎走一个，另外两个接着玩','选「各自活动」，按住工友拖一段。看他放下手里的东西，再看鞋底'),
    (sparks/'on.mkv',caps,258,'四顶安全帽，四种星光','在「工友名单」里选「全员上场 · 各自活动」。等他们站稳，轻点帽子'),
    (flight/'intercept.mkv',34,510,'谁截走了老焦的纸飞机？','三人站齐，阿溜在中间。选「隔空串门 → 纸飞机大战 · 阿溜半路截胡」'),
    (show/'hatch-laojiao.mkv',start,420,'这只雏鸟跟谁学的？','点播「今天谁带娃」，蛋弹起时点老焦'),
    (crew/'crew.mkv',team,280,'换身衣服，手上的活儿接着干','双击工友，等道具拿出来，再选「工友名单 → 当班工友换上夜班装」'),
    (lantern/'lantern.mkv',crowd,538,'萤火虫找到了停机坪','把大力和小满叫上场，选「隔空串门 → 萤火接力」'),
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
assert length==3600


def cover():
    # All four hard hats rebound on the same original-speed frame. Use the
    # unscaled Metal readback, including the tiny glints and the boot shadows.
    art=rooftop(3,93)
    heading=ImageFont.truetype(chinese,26)
    mark=Image.new('L',(116,36))
    ImageDraw.Draw(mark).text((58,17),'底下那仨',font=heading,fill=255,anchor='mm')
    mark=mark.point(lambda p: 255 if p>96 else 0)
    from PIL import ImageFilter
    outline=mark.filter(ImageFilter.MaxFilter(3))
    for mask,tone,x,y in [(outline,'#10162e',5,10),(outline,'#10162e',0,0),
                          (mark,'#f39c4d',0,5),(mark,'#fff2cb',0,0)]:
        art.paste(tone,(350+x,12+y,930+x,192+y),mask.resize((580,180),Image.Resampling.NEAREST))
    d=ImageDraw.Draw(art)
    d.text((640,229),'住在 Mac 桌面边上的像素工友',font=title,anchor='mm',
           fill='#fff6d9',stroke_width=4,stroke_fill='#343054')
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-threads','2','-i',sparks/'on.mkv',
         '-vf',f'select=eq(n\\,{caps+232})','-frames:v','1','-pix_fmt','bgra','-f','rawvideo','-']
    raw=subprocess.check_output(cmd)
    fg=np.frombuffer(raw,dtype='u1').reshape((552,1280,4))
    left=255-fg[:,:,3:4].astype('uint16')
    scene=fg[:,:,2::-1]+(np.asarray(art)*left+127)//255
    Image.fromarray(np.minimum(scene,255).astype('u1')).save(out/'cover.png',optimize=True)


cover()

def frame(i,n,t):
    _,a,count,phrase,hint=clips[i]
    image=Image.new('RGB',(1280,720),'#151b32')
    evening=i>=7 or (i==6 and n>=104)
    sky=rooftop(3 if evening else 0,t)
    if i==6 and 80<n<128:
        sky=Image.blend(rooftop(0,t),rooftop(3,t),(n-80)/48)
    image.paste(sky)
    d=ImageDraw.Draw(image)
    ink='#fff1ca' if evening else '#172849'
    d.text((54,58),'底下那仨',anchor='lm',font=title,fill=ink)
    d.text((194,59),' / '+version,anchor='lm',font=counter,fill=ink)
    d.text((1222,58),f'{i+1:02} / {len(clips):02}',anchor='rm',font=counter,fill=ink)
    d.rectangle((0,552,1279,555),fill='#35334b')
    d.rectangle((0,552,round(1280*t/(length-1)),555),fill='#ffc258')
    for j,c in enumerate(['#ffc14a','#64baff','#ff7763','#b886ff']):
        x=46+13*j
        d.rectangle((x,599,x+8,617),fill=c)
    d.text((112,608),phrase,font=headline,fill='#fff4d7',anchor='lm',stroke_width=1)
    d.text((112,668),hint,font=caption,fill='#becce3',anchor='lm')
    if i==8:
        d.rectangle((697,566,1222,707),fill='#38425a')
        d.rectangle((700,569,1219,704),fill='#090f1f')
        image.paste(Image.fromarray(colour[bits[a+n]]).resize((512,128),Image.Resampling.NEAREST),(704,573))
    if n==0:
        assert d.textlength(phrase,font=headline)<(561 if i==8 else 1110)
        assert d.textlength(hint,font=caption)<(561 if i==8 else 1110)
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
