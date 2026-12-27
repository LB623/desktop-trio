"""Cut the 2.1 showcase from three full-rate, premultiplied offscreen runs."""
import csv
from functools import lru_cache
import hashlib
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from deskpreview import rooftop
from friendPreview import glint, place
from windowsill import FONT, MONO, daylight

SIZE = 1280*552*4
TOTAL = 1800
PAPER = '#fff5dd'
INK = '#181f37'
GOLD = '#ffd384'


@lru_cache(maxsize=12)
def face(size, mono=False):
    return ImageFont.truetype(MONO if mono else FONT, size)


def take(source, start, length):
    if source.suffix=='.bgra':
        with source.open('rb') as file:
            file.seek(start*SIZE)
            for _ in range(length):
                yield file.read(SIZE)
        return
    with subprocess.Popen(['ffmpeg', '-nostdin', '-v', 'error', '-xerror',
                           '-threads', '2', '-i', source,
                           '-vf', f'trim=start_frame={start}:end_frame={start+length}',
                           '-f', 'rawvideo', '-pix_fmt', 'bgra', '-'], stdout=subprocess.PIPE) as reader:
        for _ in range(length):
            yield reader.stdout.read(SIZE)
        assert not reader.stdout.read(1) and reader.wait()==0


def simulator(path, count):
    ram=np.fromfile(path, dtype='u1').reshape(count, 4, 128)
    return np.unpackbits(ram[:, :, None, :], axis=2, bitorder='little').reshape(count, 32, 128)


def caption(frame, chapter, line, hint, cursor, before, after):
    d=ImageDraw.Draw(frame)
    d.rectangle((0, 552, 1279, 719), INK)
    d.rectangle((0, 552, 1279, 555), '#485170')
    d.rectangle((0, 552, (cursor+1)*1280//TOTAL, 555), GOLD)
    d.text((47, 591), f'底下那仨   /   2.1      ·      {chapter:02}   /   06',
           font=face(20), fill=GOLD, anchor='lm')
    d.text((45, 637), line, font=face(37), fill=PAPER, anchor='lm')
    d.text((47, 686), hint, font=face(22), fill='#d8dcef', anchor='lm')
    assert max(face(37).getlength(line),face(22).getlength(hint))<655
    if chapter>3:
        d.text((685,591),'模拟小屏  128 × 32   →',font=face(19),fill=GOLD,anchor='rm')
        return
    d.text((748, 591), 'Mac 完整包', font=face(20), fill=GOLD, anchor='lm')
    for i, (name, value) in enumerate([('2.0', before), ('2.1', after)]):
        colour=('#9da9cb', '#8fdfca')[i]
        y=632+i*42
        d.text((748, y), name, font=face(21, True), fill=colour, anchor='lm')
        d.rectangle((810, y-6, 810+round(250*value/before), y+6), colour)
        d.text((1231, y), f'{value/1048576:.1f} MiB', font=face(21, True), fill=colour, anchor='rm')


def compose(crew, post, studio, old, new, output):
    assert output.parent.is_dir() and not output.exists()
    for directory in (crew,post,studio):
        with (directory/'inputs.sha256').open() as stream:
            assert stream.readline().split()[0]==hashlib.sha256(
                Path('底下那仨.app/Contents/MacOS/VisitLive').read_bytes()).hexdigest()
    with (crew/'crew.csv').open() as table:
        rows=list(csv.DictReader(table))
    starts={row['take']:int(row['frame']) for row in rows if row['n']=='0'}
    assert rows[starts['team']+104]['night']=='1111'
    assert any(row['take']=='errand' and row['away']=='true' for row in rows)
    workers=crew/'scene.bgra' if (crew/'scene.bgra').is_file() else crew/'crew.mkv'
    mail=post/'scene.bgra' if (post/'scene.bgra').is_file() else post/'mac.mkv'
    guest=studio/'scene.bgra'
    clips=[
        (workers, starts['team']+10, 330, '四个人，一起换班', '换了工装，手上的活还在继续。'),
        (workers, starts['drag']+14, 180, '小满，借过一下', '拎起来，换上星灯，再稳稳落地。'),
        (workers, starts['errand']+155, 390, '大力出门以后', '阿溜打个哈欠，老焦还在望风。'),
        (mail, 0, 360, '云朵邮局开门啦', '绵绵一打喷嚏，信封就飞到了啾啾头上。'),
        (mail, 840, 240, '星星飞到一半', '拎走啾啾，泡泡的礼物留到下次。'),
        (guest, 900, 300, '小芽也来上班了', '工坊画的新伙伴，和绵绵、啾啾一起玩。'),
    ]
    lcd={mail:simulator(post/'display.bin',1500),guest:simulator(studio/'lcd.bin',1200)}
    colours=np.array([[197,218,155],[24,41,49]],dtype='u1')
    expected=[]
    cursor=0
    with subprocess.Popen(['ffmpeg','-nostdin','-v','error','-xerror','-f','rawvideo','-pix_fmt','rgb24',
                           '-s','1280x720','-r','60','-i','-','-an','-filter_threads','1',
                           '-c:v','libx264','-threads','3','-crf','13','-preset','veryfast',
                           '-pix_fmt','yuv420p','-movflags','+faststart',output],stdin=subprocess.PIPE) as sink:
        for chapter, (source,start,count,line,hint) in enumerate(clips,1):
            print(chapter, cursor, source.name, start, count, flush=True)
            for i, raw in enumerate(take(source,start,count)):
                assert len(raw)==SIZE
                frame=Image.new('RGB',(1280,720),INK)
                if source==workers:
                    frame.paste(rooftop(0 if chapter==1 else 3,i))
                    # Same pre-multiplied location as the original 2x stage.
                    layer=Image.frombuffer('RGBA',(1280,552),raw,'raw','RGBA',0,1)
                    rect=layer.getbbox()
                    assert rect and 0<rect[0]<rect[2]<1280 and 0<rect[1]<rect[3]<552
                    bg=np.asarray(frame.crop(rect),dtype=np.uint16)
                    fg=np.asarray(layer.crop(rect))
                    rgb=(bg*(255-fg[:,:,3:])+127)//255+fg[:,:,2::-1]
                    frame.paste(Image.fromarray(np.minimum(rgb,255).astype('u1')),rect)
                else:
                    phase=chapter-4
                    frame.paste(daylight(phase,chapter!=6),(0,40))
                    frame.paste(frame.crop((0,40,1280,41)).resize((1280,40)))
                    glint(frame,phase,i)
                    overlay=frame.crop((0,40,1280,552))
                    place(overlay,raw,1)
                    frame.paste(overlay,(0,40))
                    bits=lcd[source][start+i]
                    expected.append(bits)
                caption(frame,chapter,line,hint,cursor,old.stat().st_size,new.stat().st_size)
                if source!=workers:
                    d=ImageDraw.Draw(frame)
                    d.rounded_rectangle((715,566,1240,707),7,fill='#46516c')
                    d.rounded_rectangle((719,570,1236,703),4,fill='#0d1526')
                    frame.paste(Image.fromarray(colours[bits]).resize((512,128),Image.Resampling.NEAREST),(722,573))
                sink.stdin.write(frame.tobytes())
                cursor+=1
        sink.stdin.close()
        assert sink.wait()==0
    assert cursor==TOTAL and len(expected)==900
    panel=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-xerror','-i',output,'-vf',
        'trim=start_frame=900,crop=512:128:722:573:exact=1,scale=128:32:flags=neighbor',
        '-pix_fmt','gray','-f','rawvideo','-'])
    assert np.array_equal(np.frombuffer(panel,dtype='u1').reshape(-1,32,128)<112,np.stack(expected))
    print('PASS',cursor,'frames, 900 LCD frames and 3,686,400 LCD pixels')


if __name__=='__main__':
    compose(*map(Path,sys.argv[1:]))
