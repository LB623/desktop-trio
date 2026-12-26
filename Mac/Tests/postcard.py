"""Original pixel skyline for the preview only. Use the actual premultiplied
offscreen frames uncut at 60 Hz. No decoration is installed by the app."""
import random, math, csv, sys, subprocess as sp
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
from alpha import premultiplied

root=Path(__file__).resolve().parents[1]
out=root/'Review/过程'/'串门离屏'
work=Path((out/'验收.txt').read_text().splitlines()[0])
rng=random.Random(815)
W,H=640,276
def color(h):
    return np.array(list(bytes.fromhex(h)),dtype=float)
def palette(a,b,t):
    return tuple(np.rint(color(a)*(1-t)+color(b)*t).astype(int))

# Late summer over the rooftops. The horizon is below the eye line so
# the unmodified ink, hand-off silhouettes and particle trails read clearly.
sky=Image.new('RGB',(W,H))
d=ImageDraw.Draw(sky)
stops=[(0,'242452'),(62,'474984'),(121,'9074ae'),(165,'dd91a4'),(194,'ffbf94'),(224,'ffe2af'),(276,'fc966c')]
for (y0,a),(y1,b) in zip(stops,stops[1:]):
    for y in range(y0,y1):
        d.line((0,y,W,y),fill=palette(a,b,(y-y0)/(y1-y0)))
for i in range(106):
    x,y=rng.randrange(W),rng.randrange(135)
    d.point((x,y),rng.choice(['#8881b1','#7176a9','#c0adce','#7776a2']))
stars=[(38,63),(97,20),(226,71),(254,30),(376,37),(457,85),(506,18),(599,73)]
def cloud(x,y,scale,tone,shadow):
    def points(seq):
        return [(round(x+i*scale),round(y+j*scale)) for i,j in seq]
    d.polygon(points([(0,1),(0,-1),(21,-1),(21,-4),(26,-4),(26,-7),(38,-7),(38,-10),(44,-10),(44,-14),(51,-14),(51,-16),(68,-16),(68,-13),(74,-13),(74,-8),(97,-8),(97,-6),(101,-6),(101,-3),(119,-3),(119,-1),(135,-1),(135,1)]),tone)
    for i,j,k in [(32,-3,68),(43,-6,67),(50,-9,59),(78,-3,104),(8,5,46),(50,5,56),(19,8,26)]:
        d.line(points([(i,j),(k,j)]),shadow,max(1,round(scale)))
cloud(-37,102,1.08,'#766498','#8870ab')
cloud(410,106,.72,'#9171a5','#a37eb1')
cloud(548,123,.9,'#ac7ca8','#c18baf')
cloud(76,142,.55,'#bd86ab','#d490aa')
cloud(218,127,.36,'#a27ab3','#ad83b5')
# The crescent is cut with the untouched gradient.
disc=Image.new('L',sky.size)
m=ImageDraw.Draw(disc)
m.ellipse((546,27,576,57),fill=255)
m.ellipse((553,20,580,49),fill=0)
sky.paste('#fff2c4',mask=disc)
# Two complete takes. Start in crisp sunlight, then switch to the blue hour.
evening=sky
day=Image.new('RGB',(W,H))
d=ImageDraw.Draw(day)
stops=[(0,'4c75ac'),(60,'7dadc8'),(121,'b2d4db'),(159,'f7d5bb'),(195,'ffd29d'),(276,'faa678')]
for (y0,a),(y1,b) in zip(stops,stops[1:]):
    for y in range(y0,y1):
        d.line((0,y,W,y),fill=palette(a,b,(y-y0)/(y1-y0)))
for radius,fill in [(27,'acd0d8'),(23,'f6e1b9'),(21,'fff4cc')]:
    d.ellipse((520-radius,77-radius,520+radius,77+radius),fill='#'+fill)
cloud(436,95,.84,'#d3d9d6','#fbe6ce')
cloud(551,130,1.12,'#e6d1c1','#ffe3ca')
cloud(-12,80,.9,'#a7c7d4','#d6ded8')
cloud(52,121,.6,'#d4d7d1','#fff2df')
cloud(228,144,.58,'#efd7c3','#ffe9d5')
cloud(313,60,.42,'#98bdcf','#b3ced4')
city=Image.new('RGBA',(W,H))
d=ImageDraw.Draw(city)
for i in range(2):
    height=185+i*20
    x=-10
    while x<W:
        w=rng.randint(8,29)
        top=height+rng.randint(-16,18)
        base=['#977ca1','#665f8a'][i]
        deep=['#87739e','#57577f'][i]
        d.rectangle((x,top,x+w,H),base)
        d.rectangle((x,top,x+w//3,H),deep)
        if rng.random()<.6:d.rectangle((x+3,top-4,x+w-3,top),base)
        if rng.random()<.22:d.line((x+w//2,top-15,x+w//2,top),deep)
        for yy in range(top+4,239,6):
            for xx in range(x+3,x+w-2,5):
                if rng.random()<.25:d.line((xx,yy,xx+1,yy),'#e8ae9e' if i else '#dc9d9e')
        x+=w
# Lattice crane stays in the outer margin.
def crane(x,y,sign):
    ink='#47486b'
    def line(a,b,c,e,th=1):d.line((x+sign*a,y+b,x+sign*c,y+e),ink,th)
    for u in [0,6]:line(u,0,u,128,2)
    for j in range(5,123,8):
        line(0,j,6,j+8);line(6,j,0,j+8)
    line(-22,0,57,0,2);line(-22,5,57,5)
    for j in range(-22,55,6):
        line(j,5,j+3,0);line(j+3,0,j+6,5)
    line(3,-16,-16,0);line(3,-16,42,0);line(2,-16,2,0,2)
    for j in range(-20,-8):line(j,5,j,11)
    for j in range(5,14):line(j,6,j,12)
    line(36,6,36,23);line(35,24,37,24,2)
    d.point((x+sign*3,y-17),'#ffc882')
crane(22,156,1)
crane(619,172,-1)
x=-12
while x<W:
    y=rng.randint(211,234)
    width=rng.randint(19,53)
    d.rectangle((x,y,x+width,256),'#393956')
    d.rectangle((x-1,y-3,x+width+1,y),'#4c486a')
    for j in range(x+3,x+width-2,7):
        for k in range(y+4,247,8):
            if rng.random()<.58:
                d.rectangle((j,k,j+2,k+2),rng.choice(['#686087','#c78083','#e99a80','#696990']))
    x+=width
for x in range(-2,W+4,46):
    d.rectangle((x,241,x+2,257),'#272840')
    d.line((x,241,x+2,241),'#c68b78')
d.rectangle((0,242,W,243),'#2b2d49')
for y,c in [(253,'#dea174'),(254,'#eabb84'),(255,'#896377'),(257,'#5d4e64'),(259,'#3d344f'),(260,'#8e6672'),(262,'#28263f'),(264,'#3b3858'),(274,'#181a31')]:
    d.rectangle((0,y,W,H),c)
for x in range(0,W,80):
    d.line((x,264,x,274),'#1d2039',2)
    for u in [x-5,x+6]:
        d.rectangle((u,268,u+1,269),'#87728c')
for x in range(5,W,9):
    d.line((x,256,x-2,258),'#635067',1)
def bg(n,first):
    im=(day if first else evening).copy()
    im.paste(city,(0,0),city)
    if first:
        pen=ImageDraw.Draw(im)
        for j,(x,y) in enumerate([(95,46),(78,42),(71,52),(116,59)]):
            x+=int(n*(.18+j*.009))
            y+=round(2*math.sin(.03*n+j))
            flap=round(1.85*math.sin(n*.176+j))
            pen.line([(x-4,y+flap),(x-2,y-1),(x,y),(x+2,y-1),(x+4,y+flap)],'#54749b')
        return im.tobytes()
    pen=ImageDraw.Draw(im)
    for i,(x,y) in enumerate(stars):
        v=.5+.5*math.sin(n*.029+i*2.8)
        col=palette('8589bc','fff4d1',v)
        z=1+int(v>.85)
        pen.line((x,y-z,x,y+z),col)
        pen.line((x-1,y,x+1,y),col)
    return im.tobytes()

def run():
    takes=['retort','cheer']
    def duration(name):
        with (out/(name+'.csv')).open() as f:return len(list(csv.DictReader(f)))
    first,second=map(duration,takes)
    graph=('[0:v]scale=1280:552:flags=neighbor,format=rgb24[sky];'
           f'[1:v][2:v]concat=n=2:v=1:a=0,{premultiplied}settb=1/60,setpts=N[fg];'
           '[sky][fg]overlay=shortest=1:alpha=premultiplied:format=rgb,format=yuv420p')
    target=out/'纸飞机大战.mp4'
    args=['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-video_size','640x276','-r','60','-i','-']
    for take in takes:args+=['-i',str(work/(take+'.mkv'))]
    args+=['-filter_complex_threads','2','-filter_complex',graph,'-an','-c:v','libx264','-threads','3','-crf','13','-preset','fast','-movflags','+faststart',str(target)]
    with sp.Popen(args,stdin=sp.PIPE) as p:
        for n in range(first+second):p.stdin.write(bg(n,n<first))
        p.stdin.close()
        if p.wait():raise RuntimeError('encode failed')
    for n,name in [(285,'大力上火了'),(414,'正中胡子'),(first+356,'起跳'),(first+361,'截胡'),(first+484,'新帽子')]:
        sp.run(['ffmpeg','-v','error','-y','-ss',str(n/60),'-i',str(target),'-frames:v','1',str(out/(name+'.png'))],check=True)
    print('Uncut',first,second,'frames',target)
run()
