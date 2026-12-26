"""Check the real BGRA differences and cut a short film from the Metal readbacks."""
from pathlib import Path
import base64
import csv
import hashlib
import json
import statistics
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from deskpreview import rooftop

out=Path(sys.argv[1])


def read(mode):
    with (out/(mode+'.csv')).open() as f:
        return list(csv.DictReader(f))


def decoder(mode):
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-threads','2','-i',out/(mode+'.mkv'),
         '-pix_fmt','bgra','-f','rawvideo','-']
    return subprocess.Popen(cmd,stdout=subprocess.PIPE)


def image(process,row):
    raw=process.stdout.read(1280*552*4)
    assert base64.b64encode(hashlib.sha256(raw).digest()).decode()==row['digest'],row['i']
    return np.frombuffer(raw,dtype='<u4').reshape(552,1280)


def check(on):
    off,timing=read('off'),read('timing')
    assert len(off)==len(on)==len(timing)
    keys=['i','take','n','wire','hits','poses','origins']
    def equal(a,b,fields):
        assert len(a)==len(b)
        for u,v in zip(a,b):
            for k in fields:
                assert u[k]==v[k],(u['i'],u['take'],k)
    if (out/'previous.csv').exists():
        equal(read('previous'),off,keys+['digest','fx'])
        print('PASS previous build vs disabled, all frames and inputs')
    equal(timing,on,keys+['digest','fx'])
    equal(off,on,keys)
    for file,scale,w,h in [('normal',1,1280,1104),('slow',2,1280,1104),('1x',1,640,552)]:
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_entries',
            'stream=width,height,nb_frames,r_frame_rate',out/(file+'.mp4')]))['streams'][0]
        assert (info['width'],info['height'],int(info['nb_frames']),info['r_frame_rate'])==(w,h,scale*len(on),'60/1')
    changed=0
    counts={}
    with decoder('off') as before,decoder('on') as after,(out/'visible.csv').open('w') as log:
        log.write('take,n,actor,motion,sample,changed,free,left,right,high,low\n')
        for plain,row in zip(off,on):
            a,b=image(before,plain),image(after,row)
            diff=a!=b
            take,n=row['take'],int(row['n'])
            if '1' not in row['fx']:
                assert not diff.any(),(take,n,'unarmed')
                continue
            # An opaque original pixel must never change. A glint may peek
            # through a partially covered edge. It cannot punch a hole in it.
            assert ((a[diff]>>24)<255).all() and ((b[diff]>>24)>=(a[diff]>>24)).all(),(take,n,'occlusion')
            y,x=np.nonzero(diff)
            owners=np.zeros(len(x),dtype=np.uint8)
            for i,(pose,loc,visible) in enumerate(zip(row['poses'].split('|'),row['origins'].split('|'),row['fx'])):
                motion,frame,_,left=pose.split('.')
                if visible!='1': continue
                frame=int(frame)
                x0,y0=map(int,loc.split('.'))
                assert (motion=='tapHead' and 7<=frame<=22) or (motion=='land' and 4<=frame<=22),(take,n,pose)
                selected=(x>=x0)&(x<x0+160)
                owners[selected]+=1
                u=x[selected]-x0
                v=y[selected]-(552-y0-204)
                if int(left): u=159-u
                assert len(u)>0,(take,n,'hidden',i,pose)
                if motion=='tapHead':
                    assert v.min()>=-48 and v.max()<32,(take,n,'eyes',v.min(),v.max())
                else:
                    assert v.min()>=164 and v.max()<204,(take,n,'floating dust',v.min(),v.max())
                    if frame<7: assert u.min()>110,(take,n,'heel not planted')
                free=int(((a[y[selected],x[selected]]>>24)==0).sum())
                counts[take,i]=counts.get((take,i),0)+1
                log.write(f'{take},{n},{i},{motion},{frame},{len(u)},{free},{u.min()},{u.max()},{v.min()},{v.max()}\n')
            assert (owners==1).all(),(take,n,'missing or ambiguous owner',int((owners!=1).sum()))
            changed+=len(x)
        assert before.stdout.read()==after.stdout.read()==b''
        assert before.wait()==after.wait()==0
    for take,expected in [('caps',[32]*4),('drop',[19]*4),('night',[70]*4),('rescue',[19]*4),
                          ('edge',[19,0,0,19]),('rim',[48]*4),('single',[70])]:
        actual=[counts.get((take,i),0) for i in range(len(expected))]
        assert actual==expected,(take,actual,expected)
    ms=[float(r['ms']) for r in timing]
    print('PASS',len(on),'frames and packets, changed pixels',changed,'actor frames',sum(counts.values()))
    print('MS p95',round(statistics.quantiles(ms,n=100)[94],3),'max',round(max(ms),3),
          'over',[(i,round(t,2)) for i,t in enumerate(ms) if t>1000/60])


def movie(rows):
    font='/System/Library/Fonts/STHeiti Medium.ttc'
    title,caption,label=[ImageFont.truetype(font,n) for n in (42,27,22)]
    scenes={
        'caps':('敲一敲，四种星光','选「各自活动」，轻点安全帽。等帽檐弹起来，再看星光。'),
        'drop':('鞋底碰地，才会扬尘','按住工友拖一小段，再试一次远的。两只脚不同时落地。'),
        'night':('换上夜班装，放慢一半','在「工友名单」里选人，打开「动作与设置」，选择「半速」。'),
        'rescue':('玩到一半，拎起来','手里的道具先收好，晃一晃，脚跟踩稳了再继续。'),
        'edge':('这边挪个位置，那边接着忙','散开后，每位工友都能独自活动。旁边两位继续喝咖啡、敲键盘。'),
        'rim':('摸到帽檐，还是碰到刘海？','最后一下点在脸或发梢上，工友会回应，帽子不会冒星光。'),
        'single':('再看一遍小满的脚步','在「桌面联动」里可单独关闭「轻点帽子和落地特效」。'),
    }
    target=out/'帽檐星光.mp4'
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-n','-f','rawvideo','-pix_fmt','rgb24',
         '-s','1280x720','-framerate','60','-i','-','-c:v','libx264','-threads','3','-pix_fmt','yuv420p',
         '-crf','14','-preset','fast','-movflags','+faststart',target]
    with decoder('on') as frames,subprocess.Popen(cmd,stdin=subprocess.PIPE) as enc:
        for i,row in enumerate(rows):
            take=row['take']
            dark=take in ('night','rescue','single')
            canvas=Image.new('RGB',(1280,720),'#181c33')
            bg=rooftop(3 if dark else 0,i)
            fg=image(frames,row).view(np.uint8).reshape(552,1280,4)
            rgb=fg[:,:,2::-1]
            alpha=fg[:,:,3].astype('uint16')
            orig=np.asarray(bg)
            combo=np.minimum(255,rgb+((orig*(255-alpha[:,:,None])+127)//255)).astype('uint8')
            picture=Image.fromarray(combo)
            if take=='single':
                # Follow the lift with the camera so that both the boots and
                # the crown stay inside the 2x view, including at the apex.
                lift=int(row['origins'].split('.')[1])-28
                top=256-round(0.78*lift)
                picture=picture.crop((382,top,1022,top+276)).resize((1280,552),Image.Resampling.NEAREST)
            canvas.paste(picture)
            d=ImageDraw.Draw(canvas)
            headline,body=scenes[take]
            d.text((50,603),headline,font=title,anchor='lm',fill='#ffefc5',stroke_width=1)
            d.text((50,665),body,font=caption,anchor='lm',fill='#dce2fa')
            d.text((1230,602),f'帽檐星光   {list(scenes).index(take)+1:02d} / 07',font=label,fill='#f9ba51',anchor='rm')
            if take in ('night','single'):
                d.text((1228,659),'半速  ·  2× 局部' if take=='single' else '半速',font=label,fill='#aec2ec',anchor='rm')
            d.rectangle((0,552,round(1279*i/(len(rows)-1)),555),fill='#ffbd47')
            enc.stdin.write(canvas.tobytes())
        enc.stdin.close()
        assert frames.wait()==enc.wait()==0
    actual=subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0',
        '-show_entries','stream=nb_read_frames','-of','csv=p=0',target])
    assert int(actual)==len(rows)
    print('PASS',len(rows),'frames',target)


if __name__=='__main__':
    rows=read('on')
    check(rows)
    movie(rows)
