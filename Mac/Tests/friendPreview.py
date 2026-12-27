"""Pair 60 Hz premultiplied SpriteKit frames with the actual simulated LCD RAM."""
import csv
from functools import lru_cache
import math
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from windowsill import FONT, MONO, daylight, logo


takes=('hello','berry','bubble','carry','company','cart','solo','link','pillow')
total=3960
day,gold,night=0,1,2
amber='#ffcc7e'
paper='#fff4dc'


def scene(take,n):
    # Each description starts on a real input or a verified display transition.
    if take=='hello':
        return day,'奶糖和泡泡','在「窗边朋友」里叫它们来，轻点就会打招呼。'
    if take=='berry':
        return day,'草莓跳跳糖','双击奶糖。看草莓从一只耳朵弹到另一只。'
    if take=='bubble':
        return day,'顶出一颗星','双击泡泡。鼻尖接住气泡，两只小鳍一拍……'
    if take=='carry':
        return day,'把奶糖拎起来','拖起奶糖再松手，泡泡还在自己玩。'
    if take=='company':
        return gold,'六个朋友，六件事','四位工友各忙各的，两只小动物也来凑热闹。'
    if take=='cart':
        return gold,'小车出场','一边看工友推车，一边逗奶糖和泡泡。'
    if take=='solo':
        if n<101:return night,'今晚只留小满','换上夜班装。小屏上也只有她一个人。'
        if n<381:return night,'睡一会儿','小满打起了盹。看右边，她也慢慢闭上眼了。'
        if n<483:return night,'暂停一下','两边都停在这一帧。'
        if n<800:return night,'继续做梦','只要连着，小满睡多久，小屏就陪多久。'
        return night,'小满，醒醒啦','在 Mac 上叫醒她，小屏也跟着醒来。'
    if take=='link':
        if n<122:return night,'换奶糖打个盹','在奶糖的菜单里选「打个盹」。'
        if n<285:return night,'试试中断通信','小屏先等一等，失联满 1.4 秒才清空。'
        return night,'又接上了','从奶糖此刻的动作接着走，刚好赶上草莓跳。'
    assert take=='pillow'
    if n<285:return night,'这回一起睡','工友先闭上眼，泡泡和奶糖也慢慢睡着。'
    return night,'晚安，窗边的朋友','明天见。想早一点见面，轻点就能叫醒它们。'


@lru_cache(maxsize=10)
def face(size,mono=False):
    return ImageFont.truetype(MONO if mono else FONT,size)


def type_at(d,xy,words,size,fill,mono=False,anchor='lm'):
    f=face(size,mono)
    x0,_,x1,_=d.textbbox(xy,words,font=f,anchor=anchor)
    assert min(x0,1280-x1)>=30 and (xy[0]>=695 or x1<680),words
    d.text(xy,words,font=f,fill=fill,anchor=anchor)


@lru_cache(maxsize=6)
def board(take,phase,title,words,signal,series='窗边朋友',count=9):
    im=Image.new('RGB',(1280,720),'#1c2037')
    close=take not in ('company','cart','pillow')
    im.paste(daylight(phase,close))
    if take=='hello' and series=='窗边朋友':logo(im,'底下那仨',640,15,3)
    d=ImageDraw.Draw(im)
    d.rectangle((0,512,1279,515),'#444966')
    d.rectangle((49,546,58,555),amber)
    type_at(d,(72,550),series,20,amber)
    type_at(d,(169,551),f'/  {takes.index(take)+1:02}  ·  {count:02}',17,'#b9bfd7',True)
    type_at(d,(46,609),title,41,paper)
    type_at(d,(48,667),words,24,'#d5daeb')
    type_at(d,(704,539),'ESP32',19,paper,True)
    type_at(d,(776,539),'模拟屏',18,'#c6cce1')
    type_at(d,(850,539),'128 × 32',17,'#aeb6d0',True)
    led={'同步中':'#9ee4c0','等待连接':amber,'通信中断':amber,'失联清屏':'#c6cce1','已重连':'#9ee4c0'}[signal]
    type_at(d,(1216,539),signal,18,led,anchor='rm')
    x=1197-int(face(18).getlength(signal))
    d.ellipse((x,535,x+8,543),fill=led)
    d.rounded_rectangle((694,552,1225,699),7,fill='#404963')
    d.rounded_rectangle((698,556,1221,695),5,fill='#101528')
    return im


def glint(im,phase,f):
    # Very small distant highlights. No overlay is ever placed over a sprite.
    d=ImageDraw.Draw(im)
    if phase==night:
        for j,(x,y) in enumerate(((362,112),(848,85),(287,183),(760,185),(448,51))):
            size=round(1.6*max(0,math.cos(f/23+2*j))**4)
            if not size:continue
            d.rectangle((x-3*size,y,x+3*size+2,y+2),'#ffddb2')
            d.rectangle((x,y-3*size,x+2,y+3*size+2),paper)
    else:
        for j in range(3):
            t=(f+440*j+103)%1120
            if t>760:continue
            x=256+4*(t//4)
            y=164+j*21+4*round(1.9*math.sin(t/49+j))
            wing=3*round(math.sin(f/8+j))
            for sign in (-1,1):
                d.line([(x,y),(x+sign*6,y-3),(x+sign*12,y-3-wing)],'#7a7292',3)


def drag_cue(im,n):
    # A drawn gesture for the film only. The path follows FriendFilm's
    # offscreen displacement, above the character so the face stays clear.
    if not 75<=n<269:return
    t=min(1,max(0,(n-99)/145))
    lift=math.sin(math.pi*t)**2
    approach=max(0,99-n,n-244)/24
    x=round(500-64*lift+75*approach**2)
    # The bunny crouches before the lift. Follow the tuft through the change
    # of pose, then release as the feet touch the sill.
    y=round(289-128*lift-73*approach**2+min(23,max(0,106-n)*3.4))
    closed=99<=n<244
    hand=Image.new('RGBA',(18,18))
    d=ImageDraw.Draw(hand)
    shade,skin,light='#23233f','#efad78','#fff3d2'
    d.rectangle((5,0,12,6),shade)
    d.rectangle((6,1,11,5),skin)
    d.rectangle((6,1,10,5),light)
    d.rounded_rectangle((3,4,14,12),2,shade)
    d.rounded_rectangle((4,5,13,11),2,skin)
    d.rounded_rectangle((4,5,12,10),2,light)
    for j in range(4):
        u=3+j*3
        v=(12,13,13,12)[j] if closed else (13,16,14,12)[j]
        d.rounded_rectangle((u,9,u+3,v),1,shade)
        d.rectangle((u+1,9,u+2,v-1),skin)
        d.rectangle((u+1,8,u+2,v-2),light)
    d.rounded_rectangle((1,6,5,10),1,shade)
    d.rectangle((2,7,5,9),light)
    hand=hand.resize((54,54),Image.Resampling.NEAREST)
    alpha=hand.getchannel('A').point(lambda a:round(a*min(1,(1-approach)*4)))
    im.paste(hand,(x-27,y-43),alpha)


def place(im,raw,zoom):
    # This buffer already contains colour multiplied by alpha. Blend once;
    # a second alpha multiply would darken the antialiased sprite edges.
    src=Image.frombuffer('RGBA',(1280,552),raw,'raw','RGBA',0,1)
    x0,y0,x1,y1=src.getbbox()
    x=640+(x0-640)*zoom
    y=460+(y0-510)*zoom
    rect=(x,y,x+(x1-x0)*zoom,y+(y1-y0)*zoom)
    assert x>=0 and y>=0 and rect[2]<=1280 and rect[3]<=512,rect
    layer=src.crop((x0,y0,x1,y1))
    if zoom==2:layer=layer.resize((layer.width*2,layer.height*2),Image.Resampling.NEAREST)
    bg=np.asarray(im.crop(rect),dtype=np.uint16)
    fg=np.asarray(layer)
    bg*=255-fg[:,:,3:4]
    bg+=127
    bg//=255
    bg+=fg[:,:,2::-1]
    im.paste(Image.fromarray(np.minimum(bg,255).astype('u1')),(x,y))


def read_rows(file):
    with file.open() as stream:return list(csv.DictReader(stream))


def programme(out,proof):
    mac=read_rows(out/'friends.csv')
    lcd=read_rows(out/'display.csv')
    ram=np.fromfile(out/'display.bin',dtype='u1').reshape(-1,4,128)
    bits=np.unpackbits(ram[:,:,None,:],axis=2,bitorder='little').reshape(-1,32,128)
    assert len(mac)==len(lcd)==len(bits)==total
    assert list(dict.fromkeys(r['take'] for r in mac))==list(takes)
    for f,(a,b) in enumerate(zip(mac,lcd)):
        assert int(a['frame'])==int(b['frame'])==f
        assert bits[f].sum()==int(b['ink'])
        if not int(b['ink']):
            assert f<2 or (a['take']=='link' and 206<=int(a['n'])<285)
            continue
        source=mac[int(b['source'])]
        assert len(source['members'].split('|'))==int(b['count'])
    assert (ram[2399:2497]==ram[2399]).all()
    assert all(r['moves']=='nap' for r in mac[2280:2814])
    assert all(int(b['count'])==1 and int(b['ink']) for b in lcd[2020:2950])
    assert not bits[3156:3235].any() and lcd[3235]['source']=='3232'
    movie=out/'窗边朋友.mp4'
    rawsize=1280*552*4
    colours=np.array([[197,218,155],[24,41,49]],dtype='u1')
    source=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-threads','3','-i',out/'mac.mkv',
                             '-pix_fmt','bgra','-f','rawvideo','-'],stdout=subprocess.PIPE)
    if not proof:
        sink=subprocess.Popen(['ffmpeg','-nostdin','-v','error','-f','rawvideo','-framerate','60',
                    '-pixel_format','rgb24','-video_size','1280x720','-i','-','-threads','4','-c:v','libx264',
                    '-crf','14','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart',movie],
                    stdin=subprocess.PIPE)
    try:
        for f,(a,b) in enumerate(zip(mac,lcd)):
            raw=source.stdout.read(rawsize)
            assert len(raw)==rawsize
            if proof and f not in (111,410,699,985,1394,1840,2357,2451,3201,3325,3800):continue
            name=a['take']
            n=int(a['n'])
            phase,title,words=scene(name,n)
            signal='同步中'
            if a['signal']=='false':signal='通信中断' if int(b['ink']) else '失联清屏'
            elif not int(b['ink']):signal='等待连接'
            elif name=='link' and n>=285:signal='已重连'
            im=board(name,phase,title,words,signal).copy()
            if name!='hello':glint(im,phase,f)
            place(im,raw,2 if name in ('hello','berry','bubble','link') else 1)
            if name=='carry':drag_cue(im,n)
            if f==1394:
                cover=daylight(day,False).copy()
                logo(cover,'底下那仨',640,37)
                place(cover,raw,1)
                cover.save(out/'cover.png',optimize=True)
            image=Image.fromarray(colours[bits[f]])
            im.paste(image.resize((512,128),Image.Resampling.NEAREST),(704,562))
            ImageDraw.Draw(im).rectangle((0,512,(f+1)*1280//total,515),amber)
            if proof:im.save(out/f'proof-{f}.png')
            else:sink.stdin.write(im.tobytes())
        assert not source.stdout.read(1)
    finally:
        source.stdout.close()
        if not proof:sink.stdin.close()
        source.wait()
        if not proof:sink.wait()
    assert source.returncode==0
    if proof:return
    assert sink.returncode==0
    crop='crop=512:128:704:562:exact=1,scale=128:32:flags=neighbor'
    panel=subprocess.check_output(['ffmpeg','-v','error','-xerror','-i',movie,'-vf',crop,
                                    '-pix_fmt','gray','-f','rawvideo','-'])
    decoded=np.frombuffer(panel,dtype='u1').reshape(-1,32,128)
    assert decoded.shape==bits.shape and np.array_equal(decoded<112,bits)
    print('PASS 3960 visible Mac frames, 16,220,160 decoded LCD pixels, one timed disconnect, one live return')


if __name__=='__main__':
    programme(Path(sys.argv[1]),'--proof' in sys.argv)
