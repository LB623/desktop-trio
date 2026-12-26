"""A 25 second postcard made only from the recorded SKRenderer readbacks."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import math,random,subprocess,sys

root=Path(__file__).resolve().parents[1]
out=Path(sys.argv[1]) if len(sys.argv)>1 else root/'Review/过程'/'上班离屏'
takes=[
    ('typing',0,'你敲键盘，他们也跟着敲'),
    ('drag',0,'拎走大力，那俩接着玩'),
    ('power',0,'一个刚接上电，一个快没电'),
    ('heat',0,'扇着扇着，怎么冻住了'),
    ('cinema',0,'偷看视频，被你逮个正着'),
    ('table',44,'牌先收了，陪你加会儿班')
]
W,H=640,276
font=ImageFont.truetype('/System/Library/Fonts/STHeiti Medium.ttc',29)
rng=random.Random(815)
# The rooftop, sky and captions are preview scenery. No application UI or
# character art is drawn here. The movie uses native-size BGRA foregrounds.
def sky(day):
    im=Image.new('RGB',(W,H))
    d=ImageDraw.Draw(im)
    stops=[(0,'4d78ac'),(125,'b2d4db'),(185,'ffd39f'),(276,'ef956f')] if day else [
           (0,'242452'),(85,'544d8e'),(154,'ca80a0'),(218,'ffb08c'),(276,'fa7c6e')]
    for (y0,a),(y1,b) in zip(stops,stops[1:]):
        for y in range(y0,y1):
            t=(y-y0)/(y1-y0)
            d.line((0,y,W,y),tuple(round(x+(z-x)*t) for x,z in zip(bytes.fromhex(a),bytes.fromhex(b))))
    if day:
        for r,c in [(24,'#b8d4d8'),(22,'#f8e5bc'),(20,'#fff6cf')]:d.ellipse((524-r,64-r,524+r,64+r),c)
    else:
        for i in range(142):
            x,y=rng.randrange(W),rng.randrange(135)
            d.point((x,y),rng.choice(['#9891c1','#7169a5','#d1bace']))
        mask=Image.new('L',im.size)
        m=ImageDraw.Draw(mask)
        m.ellipse((527,34,560,67),255)
        m.ellipse((533,24,567,58),0)
        im.paste('#fff5ce',mask=mask)
    return im

clouds=Image.new('RGBA',(W,H))
c=ImageDraw.Draw(clouds)
for x,y,n in [(-15,84,1),(62,112,.6),(232,109,.4),(434,90,.72),(550,119,1)]:
    for j,k,l in [(0,0,135),(20,-3,84),(29,-6,45),(41,-9,30),(47,-12,16),(19,6,31),(63,5,16)]:
        c.rectangle((x+round(j*n),y+round(k*n),x+round((j+l)*n),y+round((k+2)*n)),(255,239,215,102))

roof=Image.new('RGBA',(W,H))
d=ImageDraw.Draw(roof)
for j,(y,col,shade) in enumerate([(186,'#947ca2','#88719b'),(207,'#67628a','#53547e'),(229,'#3f405c','#333553')]):
    x=-5
    while x<W:
        w=rng.randint(10,29)+3*j
        top=y+rng.randint(-15,14)
        d.rectangle((x,top,x+w,H),col)
        d.rectangle((x,top,x+w//3,H),shade)
        if rng.random()<.52:d.rectangle((x+3,top-4,x+w-3,top),col)
        for yy in range(top+4,253,6):
            for xx in range(x+3,x+w-2,5):
                if rng.random()<.25:d.line((xx,yy,xx+1,yy),'#efa58a' if j else '#b892aa')
        x+=w
for x in (19,613):
    sign=1 if x<50 else -1
    y=161 if x<50 else 172
    def beam(a,b,c,e,width=1):d.line((x+sign*a,y+b,x+sign*c,y+e),'#47486b',width)
    for i in [0,6]:beam(i,0,i,128,2)
    for i in range(5,123,8):beam(0,i,6,i+8);beam(6,i,0,i+8)
    for i in (0,5):beam(-18,i,48,i,2)
    for i in range(-18,48,6):beam(i,5,i+3,0);beam(i+3,0,i+6,5)
    beam(3,-16,-16,0);beam(3,-16,42,0);beam(3,-16,3,0,2)
    beam(36,6,36,23);beam(35,24,37,24,2)
    d.point((x+sign*3,y-17),'#ffc882')
for y,c in [(253,'#dea174'),(254,'#f5c587'),(255,'#956377'),(257,'#5d4e64'),(259,'#3d344f'),(260,'#8e6672'),(262,'#28263f'),(264,'#3b3858'),(274,'#181a31')]:
    d.rectangle((0,y,W,H),c)
for x in range(0,W,80):
    d.line((x,264,x,274),'#1d2039',2)
    for u in [x-5,x+6]:d.rectangle((u,268,u+1,269),'#87728c')
skies=[sky(True),sky(False)]
def rooftop(i,n):
    t=i*250+n
    im=skies[int(i>=3)].copy()
    im.paste(clouds,((t%750)//26-14,0),clouds)
    d=ImageDraw.Draw(im)
    if i<3:
        for j,(x,y) in enumerate([(47,44),(68,35),(71,52),(111,43)]):
            x+=int(t*(.09+j*.005))
            y+=round(2*math.sin(.03*t+j))
            flap=round(1.85*math.sin(t*.176+j))
            d.line([(x-4,y+flap),(x-2,y-1),(x,y),(x+2,y-1),(x+4,y+flap)],'#57779d')
    else:
        for q,(x,y) in enumerate([(38,63),(97,20),(174,71),(454,39),(467,85),(506,18),(599,73)]):
            a=math.sin(t*.027+q*2.8)
            if a>.13:
                h=1+int(a>.8)
                d.line((x,y-h,x,y+h),'#ffefc3')
                d.line((x-1,y,x+1,y),'#ffefc3')
    im.paste(roof,(0,0),roof)
    return im.resize((W*2,H*2),Image.Resampling.NEAREST)

def background(i,n,caption):
    im=rooftop(i,n)
    d=ImageDraw.Draw(im)
    d.text((640,126),caption,anchor='mm',font=font,fill='#fff0cb' if i>=3 else '#1f3053',stroke_width=0)
    return im.tobytes()

if __name__=='__main__':
    from alpha import premultiplied
    work=Path((out/'验收.txt').read_text().splitlines()[0])
    args=['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','rgb24','-video_size','1280x552','-r','60','-i','-']
    graph=''
    for idx,(take,start,caption) in enumerate(takes,1):
        args+=['-threads','2','-i',str(work/(take+'.mkv'))]
        graph+=f'[{idx}:v]trim=start_frame={start}:end_frame={start+250},settb=1/60,setpts=N[v{idx}];'
    graph+=''.join(f'[v{i}]' for i in range(1,7))+f'concat=n=6:v=1:a=0,{premultiplied}settb=1/60,setpts=N[fg];'
    graph+='[0:v][fg]overlay=shortest=1:alpha=premultiplied:format=rgb,format=yuv420p'
    target=out/'偷看你上班.mp4'
    args+=['-filter_complex_threads','2','-filter_complex',graph,'-an','-c:v','libx264','-threads','3','-crf','13','-preset','fast','-movflags','+faststart',str(target)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as p:
        for i,(_,_,caption) in enumerate(takes):
            for n in range(250):p.stdin.write(background(i,n,caption))
        p.stdin.close()
        assert p.wait()==0
    subprocess.run(['ffprobe','-v','error','-show_entries','stream=width,height,r_frame_rate,nb_frames,duration','-of','csv',str(target)],check=True)
