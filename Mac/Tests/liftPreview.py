"""Star toys, on a native-size layer over a tiny mechanical planetarium."""
import csv
from functools import lru_cache
import hashlib
from math import cos, sin, pi
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

from lightPreview import face, simulator


def circle(draw, x, y, r, colour):
    draw.ellipse((x-r,y-r,x+r,y+r), fill=colour)


def spark(draw, x, y, r, colour):
    draw.line((x-r,y,x+r,y),colour)
    draw.line((x,y-r,x,y+r),colour)
    if r>=3:
        draw.rectangle((x-1,y-1,x+1,y+1),colour)


def gear(draw, x, y, r, phase, base, metal):
    def point(rad,angle):
        return x+round(rad*cos(angle)), y+round(rad*sin(angle))
    for j in range(12):
        t=phase+pi*j/6
        draw.polygon([point(size,t+sign*.12) for size,sign in
                      [(r,-1),(r,1),(r-5,1),(r-5,-1)]],metal)
    circle(draw,x,y,r-3,metal)
    circle(draw,x,y,r-6,base)
    for j in range(3):
        t=phase+pi*j/3
        draw.line([point(r-5,t),point(5-r,t)],metal,2)
    circle(draw,x,y,4,metal)
    circle(draw,x,y,2,base)


GOLD='#ffc174'
CHALK='#ffedad'
INK='#292641'


@lru_cache(maxsize=3)
def dome(light):
    sky=Image.new('RGB',(320,138))
    d=ImageDraw.Draw(sky)
    top,bottom=([(31,29,66),(89,82,140)],[(91,84,140),(251,200,163)],
                [(60,106,151),(249,226,179)])[light]
    for y in range(130):
        d.line((0,y,319,y),tuple(a+(b-a)*(y//3)//43 for a,b in zip(top,bottom)))  # bands
    # Faint distant rooftops, a scalloped ledge and two brass uprights.
    for k in range(2):
        tint=(('#625893','#4e497e'),('#e6a896','#cc8890'),('#cdc7ad','#9eadb0'))[light][k]
        for j in range(22):
            x=(j*19+7*k)%355-17
            y=114+(j*j+7*j+4*k)%12+5*k
            d.rectangle((x,y-2,x+17,130),tint)
            d.polygon([(x-1,y-2),(x+8,y-6),(x+18,y-2)],tint)
    for x in (2,311):
        d.rectangle((x,0,x+6,130),INK)
        d.rectangle((x+1,0,x+4,130),'#915775')
        d.line((x+1,0,x+1,130),GOLD)
        for y in (29,32,119,122,125):
            d.rectangle((x-2,y,x+8,y+1),'#c17d68')
            d.line((x,y,x+6,y),CHALK)
    for y,colour in enumerate([CHALK,CHALK,GOLD,GOLD,'#ac605c','#713c5c','#8d535d','#713c5c',INK,INK]):
        d.line((0,y+128,319,y+128),colour)
    for x in range(4,320,16):
        d.line((x,133,x,135),'#4b3456')
        d.line((x+1,133,x+1,135),'#c27764')
        d.point((x+4,134),GOLD)
    for j in range(65):
        x=12+(113*j)%296
        y=6+(j*j*11+j*37)%87
        if j%7:
            d.point((x,y),('#958cc2','#f6c1b4','#f3e8be')[light])
        else:
            spark(d,x,y,1,CHALK)
    return sky


@lru_cache(maxsize=12)
def theatre(light, beat):
    image=dome(light).copy()
    d=ImageDraw.Draw(image)
    # The clock is above the highest flying toy. Its metal rim sits behind the gears.
    t=beat*pi/360
    for shift in (-1,1):
        x=160+shift*83
        d.arc((x-81,-100,x+81,24),0,180,'#aa7786',2)
        for j in range(9):
            a=(j+1)*pi/10
            px=x+round(81*cos(a))
            py=-38+round(62*sin(a))
            circle(d,px,py,2,INK)
            circle(d,px,py,1,GOLD)
        gear(d,160+shift*134,0,26,t,INK,'#ba7664')
        gear(d,160+shift*100,0,14,-2*t+.1,INK,GOLD)
        spark(d,x,34,2+round(sin(t*6+shift)),CHALK)
    for r,c in [(29,INK),(28,'#bd7560'),(26,GOLD),(25,INK),(23,'#58416c'),(21,INK)]:
        circle(d,160,2,r,c)
    for i in range(13):
        a=pi*i/12
        x=160+round(23*cos(a))
        y=2+round(23*sin(a))
        circle(d,x,y,int(i%3==0),CHALK)
    for rad,angle,tint in [(17,t/3+pi/5,CHALK),(12,t/36+pi*.72,GOLD)]:
        d.line((160,2,160+round(rad*cos(angle)),2+round(rad*sin(angle))),tint,2)
    circle(d,160,2,4,'#c9785d')
    spark(d,160,2,3,CHALK)
    for j in range(7):
        x=36+j*41
        y=31+(19*j)%14
        spark(d,x,y,1+round(sin(t*5+j)),CHALK)
    return image.resize((1280,552),Image.Resampling.NEAREST)


def frames(path, take, width, start, length):
    with subprocess.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-threads','2',
            '-i',path/(take+'.mkv'),'-vf',f'trim=start_frame={start}:end_frame={start+length}',
            '-f','rawvideo','-pix_fmt','bgra','-'],stdout=subprocess.PIPE) as reader:
        for _ in range(length):
            raw=reader.stdout.read(width*348*4)
            assert len(raw)==width*348*4
            yield raw
        assert not reader.stdout.read(1) and reader.wait()==0


def overlay(frame, raw, width):
    rgba=Image.frombuffer('RGBA',(width,348),raw,'raw','RGBA',0,1)
    rect=rgba.getbbox()
    assert rect and 0<rect[0]<rect[2]<width and 0<rect[1]<rect[3]<348
    offset=((1280-width)//2,172)
    box=tuple(n+offset[j%2] for j,n in enumerate(rect))
    bg=np.asarray(frame.crop(box),dtype=np.uint16)
    fg=np.asarray(rgba.crop(rect))
    rgb=(bg*(255-fg[:,:,3:])+127)//255+fg[:,:,2::-1]
    frame.paste(Image.fromarray(np.minimum(rgb,255).astype('u1')),box)


def preview(path,output):
    app=Path('底下那仨.app/Contents/MacOS/VisitLive')
    with (path/'inputs.sha256').open() as listing:
        assert listing.readline().split()[0]==hashlib.sha256(app.read_bytes()).hexdigest()
    clips=[
        ('boost',0,348,2,'一人一件小玩具','大力打出星星，阿溜吹泡泡，老焦放飞纸飞机。'),
        ('pull',0,348,1,'先把锤子放下','玩到一半，三个人先后被拎走了。'),
        ('pullhalf',162,360,0,'慢一点，再看一遍','半速回放 · 留意道具离手、身体摆动和落地。'),
        ('night',0,348,1,'换个方向，再来一次','大力换上夜班装，三个人都朝向了另一边。'),
        ('dream',0,636,0,'梦里也有星星','星光从大力传到阿溜，又飘到老焦那里。'),
    ]
    total=sum(c[2] for c in clips)
    colours=np.array([[207,226,166],[23,39,47]],dtype='u1')
    expected=[]
    stamps={}
    with subprocess.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-f','rawvideo','-pix_fmt','rgb24',
                           '-s','1280x720','-r','60','-i','-','-an','-filter_threads','1','-c:v','libx264',
                           '-threads','3','-crf','13','-preset','veryfast','-pix_fmt','yuv420p',
                           '-movflags','+faststart',output],stdin=subprocess.PIPE) as sink:
        for chapter,(name,start,length,light,title,line) in enumerate(clips,1):
            width=1152 if name.startswith('pull') else 864
            with (path/(name+'.csv')).open() as stream:
                rows=list(csv.DictReader(stream))
            assert all(r['edgeInk']=='0' for r in rows)
            if name=='pull':
                for actor,tool,n in [('dali','mallet',109),('aliu','bubble',153),('laojiao','glider',194)]:
                    assert 'prop_'+tool in rows[n]['event']
                    assert 'pickup-visible-'+actor in rows[n+9]['event']
                    assert 'tools-gone-'+actor in rows[n+10]['event']
            if name=='night':
                assert rows[0]['dali_skin']=='night'
            lcd=simulator(path/(name+'.bin'),len(rows))
            assert face(22).getlength(line)<645 and face(38).getlength(title)<645
            print(chapter,len(expected),name,start,length,flush=True)
            for i,raw in enumerate(frames(path,name,width,start,length)):
                if name.startswith('pull'):
                    n=int(rows[start+i]['logical'])
                    digest=hashlib.sha256(raw).digest()
                    if name=='pull':
                        stamps[n]=digest
                    else:
                        assert n==(start+i)//2 and digest==stamps[n]
                frame=Image.new('RGB',(1280,720),'#1d1a32')
                frame.paste(theatre(light,len(expected)//4))
                overlay(frame,raw,width)
                d=ImageDraw.Draw(frame)
                d.rectangle((0,552,1279,555),'#524364')
                d.rectangle((0,552,(len(expected)+1)*1280//total,555),GOLD)
                d.text((45,590),f'底下那仨   /   2.6     ·     星星玩具铺     {chapter:02}   /   05',
                       font=face(20),anchor='lm',fill=GOLD)
                d.text((43,635),title,font=face(38),anchor='lm',fill='#fff5df')
                d.text((45,686),line,font=face(22),anchor='lm',fill='#e9dfef')
                d.text((682,590),'模拟小屏  128 × 32   →',font=face(19),anchor='rm',fill=GOLD)
                d.rounded_rectangle((715,566,1240,707),7,fill='#695273')
                d.rounded_rectangle((719,570,1236,703),4,fill='#110f24')
                bits=lcd[start+i]
                expected.append(bits)
                frame.paste(Image.fromarray(colours[bits]).resize((512,128),Image.Resampling.NEAREST),(722,573))
                sink.stdin.write(frame.tobytes())
        sink.stdin.close()
        assert sink.wait()==0
    assert len(expected)==total==2040
    panel=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',output,'-vf',
        'crop=512:128:722:573:exact=1,scale=128:32:flags=neighbor','-pix_fmt','gray','-f','rawvideo','-'])
    assert np.array_equal(np.frombuffer(panel,dtype='u1').reshape(-1,32,128)<112,np.stack(expected))
    print('PASS',total,'BGRA frames and',total*128*32,'controller RAM pixels')


if __name__=='__main__':
    preview(*map(Path,sys.argv[1:]))
