"""A shift on the roof. Read the two native-size layers and the LCD controller RAM."""
import csv
import hashlib
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

from deskpreview import rooftop
from lightPreview import face, simulator, take, SIZE


def overlay(frame, raw):
    assert len(raw)==SIZE
    rgba=Image.frombuffer('RGBA',(1280,552),raw,'raw','RGBA',0,1)
    rect=rgba.getbbox()
    assert rect and 0<rect[0]<rect[2]<1280 and 0<rect[1]<rect[3]<552
    bg=np.asarray(frame.crop(rect),dtype=np.uint16)
    fg=np.asarray(rgba.crop(rect))
    rgb=(bg*(255-fg[:,:,3:])+127)//255+fg[:,:,2::-1]
    frame.paste(Image.fromarray(np.minimum(rgb,255).astype('u1')),rect)


def preview(crew,pocket,output):
    app=Path('底下那仨.app/Contents/MacOS/VisitLive')
    with (crew/'inputs.sha256').open() as manifest:
        assert manifest.readline().split()[0]==hashlib.sha256(app.read_bytes()).hexdigest()
    ledgers={}
    lcd={}
    for path,table in ((crew,'crew'),(pocket,'stage')):
        with (path/(table+'.csv')).open() as stream:
            rows=list(csv.DictReader(stream))
        ledgers[path]=rows
        lcd[path]=simulator(path/'display.bin',len(rows))
    assert sum(r['seated']=='true' for r in ledgers[pocket] if r['take']=='delivery')==76
    assert any(r['away']=='true' for r in ledgers[crew] if r['take']=='errand')
    clips=[
        (crew,'team',10,330,'谁先换好夜班装','四人同时换装，手上的活一拍也没停。'),
        (crew,'drag',14,180,'借过，小满','在半空换上星灯，松手后稳稳落地。'),
        (pocket,'delivery',12,420,'给阿溜留个座','等两边都抬稳，他才跳上箱子。'),
        (crew,'errand',155,390,'大力出门了','阿溜打个哈欠，老焦还在望风。'),
        (pocket,'plane',18,390,'老焦的纸飞机','从一边飞到另一边，看看谁接住了。'),
        (crew,'doze',16,450,'梦里也能换班','先眯一会儿。醒来，牌局接着玩。'),
    ]
    total=sum(clip[3] for clip in clips)
    colours=np.array([[207,226,166],[23,39,47]],dtype='u1')
    expected=[]
    with subprocess.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-f','rawvideo','-pix_fmt','rgb24',
                           '-s','1280x720','-r','60','-i','-','-an','-filter_threads','1','-c:v','libx264',
                           '-threads','3','-crf','13','-preset','veryfast','-pix_fmt','yuv420p',
                           '-movflags','+faststart',output],stdin=subprocess.PIPE) as sink:
        for chapter,(path,action,offset,length,title,line) in enumerate(clips,1):
            rows=ledgers[path]
            start=next(i for i,row in enumerate(rows) if row['take']==action)+offset
            assert rows[start+length-1]['take']==action and face(22).getlength(line)<645
            movie=path/('crew.mkv' if path==crew else 'mac.mkv')
            print(chapter,len(expected),action,start,length,flush=True)
            for i,raw in enumerate(take(movie,start,length)):
                frame=Image.new('RGB',(1280,720),'#171f36')
                frame.paste(rooftop(0 if chapter<4 else 3,i))
                overlay(frame,raw)
                d=ImageDraw.Draw(frame)
                gold='#ffd480'
                d.rectangle((0,552,1279,555),'#465571')
                d.rectangle((0,552,(len(expected)+1)*1280//total,555),gold)
                d.text((45,590),f'底下那仨   /   2.3     ·     屋顶值班记     {chapter:02}   /   06',
                       font=face(20),anchor='lm',fill=gold)
                d.text((43,635),title,font=face(38),anchor='lm',fill='#fff5df')
                d.text((45,686),line,font=face(22),anchor='lm',fill='#d9deef')
                d.text((682,590),'模拟小屏  128 × 32   →',font=face(19),anchor='rm',fill=gold)
                d.rounded_rectangle((715,566,1240,707),7,fill='#46516c')
                d.rounded_rectangle((719,570,1236,703),4,fill='#0d1526')
                bits=lcd[path][start+i]
                expected.append(bits)
                frame.paste(Image.fromarray(colours[bits]).resize((512,128),Image.Resampling.NEAREST),(722,573))
                sink.stdin.write(frame.tobytes())
        sink.stdin.close()
        assert sink.wait()==0
    assert len(expected)==total==2160
    panel=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',output,'-vf',
        'crop=512:128:722:573:exact=1,scale=128:32:flags=neighbor','-pix_fmt','gray','-f','rawvideo','-'])
    assert np.array_equal(np.frombuffer(panel,dtype='u1').reshape(-1,32,128)<112,np.stack(expected))
    print('PASS',total,'BGRA frames and',total*128*32,'controller RAM pixels')


if __name__=='__main__':
    preview(*map(Path,sys.argv[1:]))
