"""Three outcomes recorded from the same interactive Theatre and packed art."""
import csv
import statistics
import subprocess
import sys
from pathlib import Path

from PIL import ImageDraw,ImageFont
from alpha import premultiplied
from deskpreview import rooftop

out=Path(sys.argv[1])
studio=Path((out/'record.log').read_text().splitlines()[0])
takes=[
    ('dali','蛋弹起来时，点一个工友','小锤子，先拿师傅练手'),
    ('aliu','这回，点蓝帽子','连打盹都学会了'),
    ('laojiao','再试试红帽子','老焦的底牌藏不住了'),
]

def frames(name):
    with (out/(name+'.csv')).open() as reader:
        rows=list(csv.DictReader(reader))
    times=[float(r['renderMS']) for r in rows]
    print(name,len(rows),'frames, p95 %.3f ms, peak %.3f ms'%
          (statistics.quantiles(times,n=100)[94],max(times)),
          'over',[(i,round(t,2)) for i,t in enumerate(times) if t>1000/60])
    return rows

def pixels(name):
    hashes=subprocess.check_output(['ffmpeg','-v','error','-threads','2','-i',studio/(name+'.mkv'),
                                    '-pix_fmt','bgra','-f','framemd5','-'],text=True)
    return [row.split(',')[-1] for row in hashes.splitlines() if not row.startswith('#')]

starts=[]
for who,_,_ in takes:
    name='hatch-'+who
    rows=frames(name)
    slow=frames(name+'half')
    elapsed=[r for r in rows if r['beat']=='hatch']
    assert [int(r['i']) for r in elapsed]==list(range(396))
    assert [r['hit'] for r in elapsed if r['hit']]==[who]
    assert all(r['caught']=='0' and r['deliveries']=='0' for r in rows)
    assert 'prop_egg' in elapsed[198]['props'] and 'prop_chick' in elapsed[263]['props']
    assert all((r['beat'],r['i'],r['props'])==(s['beat'],s['i'],s['props'])
               for r,s in zip(rows,slow[::2]))
    raw=pixels(name)
    assert len(raw)==528 and pixels(name+'half')==[h for h in raw for _ in range(2)]
    starts.append(int(elapsed[0]['frame'])-8)
print('PASS three complete routes, 60 Hz poses, exact half-speed repeats and live taps')

font=ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',32)
figures=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',20)
def setting(i,n):
    image=rooftop(0 if i==0 else 3,i*420+n)
    draw=ImageDraw.Draw(image)
    ink='#fff3d0' if i else '#17284b'
    caption=takes[i][1 if n<232 else 2]
    draw.text((640,62),caption,anchor='mm',font=font,fill=ink)
    draw.text((60,62),f'0{i+1} / 03',anchor='lm',font=figures,fill=ink)
    for j,color in enumerate(['#ffbf30','#67bbff','#ff7460']):
        x=1134+j*33
        draw.rectangle((x-2,53,x+18,71),fill='#25213c')
        draw.rectangle((x+1,56,x+15,68),fill=color if i==j else '#686786')
    return image.tobytes()

target=out/'今天谁带娃.mp4'
args=['ffmpeg','-nostdin','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24',
      '-video_size','1280x552','-framerate','60','-i','-']
graph=''
for i,((who,_,_),start) in enumerate(zip(takes,starts),1):
    args+=['-threads','2','-i',str(studio/f'hatch-{who}.mkv')]
    graph+=f'[{i}:v]trim=start_frame={start}:end_frame={start+420},settb=1/60,setpts=N[v{i}];'
graph+=f'[v1][v2][v3]concat=n=3:v=1:a=0,{premultiplied}settb=1/60,setpts=N[fg];'
graph+='[0:v][fg]overlay=x=102:y=106:shortest=1:alpha=premultiplied:format=rgb,format=yuv420p'
args+=['-filter_complex_threads','2','-filter_complex',graph,'-an','-c:v','libx264','-threads','3',
       '-crf','13','-preset','fast','-movflags','+faststart',str(target)]
with subprocess.Popen(args,stdin=subprocess.PIPE) as process:
    for i in range(3):
        for n in range(420):
            process.stdin.write(setting(i,n))
    process.stdin.close()
    assert process.wait()==0
print(target)
