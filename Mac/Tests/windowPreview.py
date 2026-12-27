"""Assemble 2× layer readbacks and their matching simulated LCD outputs."""
import csv
import hashlib
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

from friendPreview import glint, place
from lightPreview import face, simulator, take
from windowsill import daylight


def preview(post, studio, output):
    digest=hashlib.sha256(Path('底下那仨.app/Contents/MacOS/VisitLive').read_bytes()).hexdigest()
    for p in post,studio:
        with (p/'inputs.sha256').open() as stream:
            assert stream.readline().split()[0]==digest
    with (post/'post.csv').open() as stream:
        visits=list(csv.DictReader(stream))
    assert visits[967]['gift']=='star' and 'lift' in visits[968]['roster']
    assert visits[1220]['count']=='3'
    with (studio/'personal.csv').open() as stream:
        guests=list(csv.DictReader(stream))
    assert guests[318]['action']==guests[686]['action']=='lift'
    assert len(guests[1026]['roster'].split())==2
    # Each take preserves the scene clock, alpha and feet. The gestures
    # and replacement project have already run in the signed scene code.
    clips=[
        (post,1080,420,0,'窗台上的早班','奶糖打起盹，泡泡走开，绵绵和啾啾各忙各的。'),
        (post,360,360,0,'从另一边飞来的回礼','昨天收到一封信，今天还你一架纸飞机。'),
        (post,840,240,1,'星星，还没接住','半空拎起啾啾，这份礼物留到下次。'),
        (studio,290,300,1,'今天小芽来做客','拎起来，放回去。轻点睡着的小芽，叫醒它。'),
        (studio,600,300,2,'试试豆丁','换个伙伴，落地后取消试用，小芽就回来了。'),
        (studio,900,300,2,'等啾啾回来','它走开时，另外两位继续玩，小屏也跟着换人。'),
    ]
    total=sum(row[2] for row in clips)
    panels={post:simulator(post/'display.bin',1500),
            studio:simulator(studio/('lcd.bin' if (studio/'lcd.bin').exists() else 'display.bin'),1200)}
    colors=np.array([[204,225,164],[22,40,48]],dtype='u1')
    expected=[]
    with subprocess.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-f','rawvideo','-pix_fmt','rgb24',
                           '-s','1280x720','-r','60','-i','-','-an','-filter_threads','1','-c:v','libx264',
                           '-threads','3','-crf','13','-preset','veryfast','-pix_fmt','yuv420p',
                           '-movflags','+faststart',output],stdin=subprocess.PIPE) as sink:
        for index,(path,start,count,phase,title,line) in enumerate(clips,1):
            print(index,len(expected),title,flush=True)
            assert face(22).getlength(line)<650
            source=path/'scene.bgra' if (path/'scene.bgra').is_file() else path/'mac.mkv'
            for i,raw in enumerate(take(source,start,count)):
                frame=Image.new('RGB',(1280,720),'#171f37')
                scene=daylight(phase,index in (4,5)).copy()
                glint(scene,phase,len(expected))
                place(scene,raw,2 if index in (4,5) else 1)
                frame.paste(scene,(0,40))
                frame.paste(scene.crop((0,0,1280,1)).resize((1280,40)))
                d=ImageDraw.Draw(frame)
                d.rectangle((0,552,1279,555),'#465571')
                d.rectangle((0,552,(len(expected)+1)*1280//total,555),'#ffcb76')
                d.text((46,589),f'底下那仨    /    2.2      ·      窗边小事      {index:02} / 06',
                       font=face(20),fill='#ffcb76',anchor='lm')
                d.text((44,637),title,font=face(38),fill='#fff6e5',anchor='lm')
                d.text((46,685),line,font=face(22),fill='#d6dbef',anchor='lm')
                d.text((685,589),'模拟小屏  128 × 32   →',font=face(19),fill='#ffcb76',anchor='rm')
                d.rounded_rectangle((715,566,1240,707),7,fill='#46516c')
                d.rounded_rectangle((719,570,1236,703),4,fill='#0d1526')
                bits=panels[path][start+i]
                expected.append(bits)
                frame.paste(Image.fromarray(colors[bits]).resize((512,128),Image.Resampling.NEAREST),(722,573))
                sink.stdin.write(frame.tobytes())
        sink.stdin.close()
        assert sink.wait()==0 and len(expected)==total
    tile=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',output,'-vf',
        'crop=512:128:722:573:exact=1,scale=128:32:flags=neighbor','-pix_fmt','gray','-f','rawvideo','-'])
    assert np.array_equal(np.frombuffer(tile,dtype='u1').reshape(total,32,128)<112,np.stack(expected))
    print('PASS',total,'frames and',total*4096,'LCD pixels')


if __name__=='__main__':
    preview(*map(Path,sys.argv[1:]))
