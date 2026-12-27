"""Waiting for a cable car. Read the two native-size layers and the LCD controller RAM."""
import csv
import hashlib
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

from station import station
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
    for directory in (crew,pocket):
        with (directory/'inputs.sha256').open() as manifest:
            assert manifest.readline().split()[0]==hashlib.sha256(app.read_bytes()).hexdigest()
    ledgers={}
    lcd={}
    for path,table in ((crew,'crew'),(pocket,'stage')):
        with (path/(table+'.csv')).open() as stream:
            rows=list(csv.DictReader(stream))
        ledgers[path]=rows
        lcd[path]=simulator(path/'display.bin',len(rows))
    assert sum(r['seated']=='true' for r in ledgers[pocket] if r['take']=='delivery')==76
    assert any(r['event']=='encore' for r in ledgers[pocket] if r['take']=='guest')
    assert any(r['pose']=='nap' for r in ledgers[crew] if r['take']=='doze')
    clips=[
        (pocket,'plane',12,420,'飞一架纸飞机','等车的时候，纸飞机先出发了。'),
        (pocket,'guest',4,288,'四个人，四件事','喝咖啡、敲键盘、看电影。小满这边亮了起来。'),
        (pocket,'away',226,360,'大力出门了','桌旁还剩两位，他们各自忙了起来。'),
        (pocket,'delivery',20,408,'搭个顺风车','大力和老焦一人一头，阿溜坐上箱子搭个便车。'),
        (crew,'drag',14,180,'帽檐上的星星','拎起小满，半空中换两次衣服。'),
        (crew,'doze',20,444,'再眯一会儿','趁大伙儿睡着换身衣服，醒来接着打牌。'),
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
                frame.paste(station((0,0,1,1,2,2)[chapter-1],len(expected)))
                overlay(frame,raw)
                d=ImageDraw.Draw(frame)
                gold='#ffd480'
                d.rectangle((0,552,1279,555),'#465571')
                d.rectangle((0,552,(len(expected)+1)*1280//total,555),gold)
                d.text((45,590),f'底下那仨   /   2.5     ·     雪山缆车站     {chapter:02}   /   06',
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
    assert len(expected)==total==2100
    panel=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',output,'-vf',
        'crop=512:128:722:573:exact=1,scale=128:32:flags=neighbor','-pix_fmt','gray','-f','rawvideo','-'])
    assert np.array_equal(np.frombuffer(panel,dtype='u1').reshape(-1,32,128)<112,np.stack(expected))
    print('PASS',total,'BGRA frames and',total*128*32,'controller RAM pixels')


if __name__=='__main__':
    preview(*map(Path,sys.argv[1:]))
