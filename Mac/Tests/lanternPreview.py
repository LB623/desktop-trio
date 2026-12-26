"""Match the relay to the simulated display RAM before cutting the short."""
import csv
import json
from pathlib import Path
import statistics
import subprocess
import sys

import numpy as np
from PIL import Image,ImageDraw,ImageFont
from alpha import premultiplied
from deskpreview import rooftop

out=Path(sys.argv[1])
def read(name):
    with (out/name).open() as f:
        return list(csv.DictReader(f))

mac=read('light.csv')
lcd=read('display.csv')
ram=np.fromfile(out/'display.bin',dtype='u1').reshape(-1,4,128)
bits=np.unpackbits(ram[:,:,None,:],axis=2,bitorder='little').reshape(-1,32,128)
assert len(mac)+175==len(lcd)==len(bits)
assert np.array_equal(bits.sum(axis=(1,2)),[int(r['ink']) for r in lcd])
assert (out/'raw.bin').stat().st_size==512*len(mac)
for name,rate in [('normal',1),('slow',2)]:
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_entries',
        'stream=width,height,nb_frames,r_frame_rate',out/(name+'.mp4')]))['streams'][0]
    assert (meta['width'],meta['height'],int(meta['nb_frames']),meta['r_frame_rate'])==(1280,1104,rate*len(mac),'60/1')

starts,counts={},{}
for i,m in enumerate(mac):
    key=m['take']
    starts.setdefault(key,i)
    counts[key]=counts.get(key,0)+1
    assert i==int(m['frame'])==starts[key]+int(m['n']) and int(m['ink'])>0
    assert int(m['light'])==int(m['who']!='-')+int(m['air']=='true')<=1
    if m['light']=='1':
        assert int(m['focus'])==4 and 3<=int(m['mx'])<=124 and 3<=int(m['my'])<=29
        assert bool(int(m['owners']))==(m['who']!='-')
    else:
        assert m['owners']==m['focus']=='0'
    d=lcd[i]
    j=int(d['source'])
    if j<0:
        assert i<3 and d['ink']=='0'
        continue
    assert 0<=i-j<=5 and int(d['sequence'])==j+1 and int(d['ink'])>0
    for field in ('prop','owners','focus','count'):
        assert d[field]==mac[j][field],(i,j,field)
assert any(r['ink']=='0' for r in lcd[len(mac):]) and lcd[-1]['ink']!='0'
for name,first in starts.items():
    clip=mac[first:first+counts[name]]
    ms=[float(r['elapsedMS']) for r in clip]
    print(name,len(clip),'Metal frames, p95 %.3f ms, peak %.3f ms'%(statistics.quantiles(ms,n=100)[94],max(ms)),
          'over',[(i,round(t,2)) for i,t in enumerate(ms) if t>1000/60])
    for row in clip:
        if row['event'] not in ('release','helmet','send-back','palm'): continue
        k=int(row['frame'])
        # Every transition must be visible on the simulated, slower LCD.
        seen=next(r for r in lcd[k:k+7] if int(r['source'])>=k)
        assert row['owners']==seen['owners'] and seen['focus']==row['focus']=='4'
        print('  ',row['event'],k,'→',seen['frame'],'owner bits',row['owners'])

chapters=[
    ('pair',False,'它把安全帽当成了停机坪','小满和大力都在时，按住 Option 点小满'),
    ('crowd',False,'小满换了衣服，萤火虫还认得她','试试「工友名单」里每个人的「动作与设置」'),
    ('miss',True,'小满被拎走了，谁来照顾它？','等萤火虫飞出去，再把小满拖到一旁'),
]
cuts=[]
for key,*_ in chapters:
    start=starts[key]
    # Keep both clocks aligned. Wait for the first sample from this take
    # so the cut never shows the previous cast on the slower LCD.
    ready=next(i for i in range(start,start+14) if int(lcd[i]['source'])>=start)
    cuts.append((ready,start+counts[key]-ready))
assert cuts==sorted(cuts)
total=sum(count for _,count in cuts)
title,body,label=[ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',n) for n in [36,24,20]]
def background(i,t,index):
    _,dark,top,tip=chapters[i]
    image=Image.new('RGB',(1280,720),'#181f36')
    image.paste(rooftop(3 if dark else 0,t))
    d=ImageDraw.Draw(image)
    d.rectangle((0,552,1279,555),fill='#38415c')
    d.rectangle((0,552,round(1279*t/(total-1)),555),fill='#ffcc56')
    d.text((48,588),f'萤火接力   {i+1:02} / {len(chapters):02}',anchor='lm',font=label,fill='#ffcc56')
    d.text((48,635),top,anchor='lm',font=title,fill='#fff6d7',stroke_width=1)
    d.text((48,685),tip,anchor='lm',font=body,fill='#c3d4ec')
    # No interpolation or compositing over the actual LCD pixel grid.
    d.rounded_rectangle((748,579,1234,700),12,fill='#323d57')
    d.text((777,620),'ESP32',anchor='lm',font=label,fill='#b5cce3')
    d.text((777,656),'模拟',anchor='lm',font=label,fill='#b5cce3')
    pixels=np.where(bits[index,:,:,None],[20,52,54],[193,220,164]).astype('u1')
    image.paste(Image.fromarray(pixels).resize((384,96),Image.Resampling.NEAREST),(838,592))
    return image.tobytes()

cmd=['ffmpeg','-nostdin','-n','-v','error','-f','rawvideo','-pix_fmt','rgb24',
     '-video_size','1280x720','-framerate','60','-i','-','-threads','2','-i',out/'lantern.mkv']
selection='+'.join(f'between(n,{start},{start+count-1})' for start,count in cuts)
graph=f"[1:v]{premultiplied}select='{selection}',settb=1/60,setpts=N[fg];[0:v][fg]overlay=shortest=1:alpha=premultiplied:format=rgb,format=yuv420p"
target=out/'萤火接力.mp4'
cmd+=['-filter_complex_threads','2','-filter_complex',graph,'-an','-c:v','libx264',
      '-threads','3','-preset','fast','-crf','14','-movflags','+faststart',target]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as p:
    frame=0
    for i,(first,count) in enumerate(cuts):
        print('cut',frame,chapters[i][0],flush=True)
        for n in range(count):
            p.stdin.write(background(i,frame,first+n))
            frame+=1
    p.stdin.close()
    assert p.wait()==0
actual=subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0',
    '-show_entries','stream=nb_read_frames','-of','csv=p=0',target])
assert int(actual)==total
print('PASS',total,'frames',target)
