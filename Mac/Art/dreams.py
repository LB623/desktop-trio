"""Small night skies, drawn directly on a two-pixel grid at each frame."""
from archive import res,Bank,dump
from PIL import Image,ImageDraw
from math import pi,sin,cos
import numpy as np
D='201b39'
W,H=152,124

def render(name,i):
    t=i*2*pi/144
    pic=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(pic)
    def oval(x,y,a,b,c,r=0,stroke=D):
        d.ellipse((round(x-a),round(y-b),round(x+a),round(y+b)),'#'+c,'#'+stroke if r else None,r)
    def box(x,y,w,h,c,r=0,stroke=D):
        d.rectangle((round(x),round(y),round(x+w-1),round(y+h-1)),'#'+c,'#'+stroke if r else None,r)
    def poly(c,*pts):
        d.polygon([(round(x),round(y)) for x,y in pts],fill='#'+c)
    def shine(x,y,s,c):
        if s<1: return
        box(x-1,y-s,3,1+2*s,c)
        box(x-s,y-1,1+2*s,3,c)
        if s>3:box(x-2,y-2,5,5,c)
        box(x,y,1,1,'ffffff')
    def star(x,y,r,a):
        for j,c in [(0,D),(3,'e58628'),(5,'ffcd32'),(9,'ffe967')]:
            def pt(k):
                theta=a+(.4*k-1)*pi/2
                rr=(r-j)*(1 if k%2==0 else .57)
                return x+rr*cos(theta),y+rr*sin(theta)-(1 if j>4 else 0)
            poly(c,*map(pt,range(10)))
        for side in [-1,1]:
            if name=="dali" and 98<=i<=104:
                box(x+side*7-2,y,5,2,D)
                continue
            oval(x+side*7,y,2,3,D)
            box(x+side*7,y-2,1,1,'ffffff')
            oval(x+side*11,y+4,2,1,'ec8b38')
        box(x-2,y+4,5,2,'9d4933')
        shine(x-6,y-10,3,'fffad7')
    if name=='spark':
        pic=Image.new('RGBA',(104,68))
        d=ImageDraw.Draw(pic)
        for j in range(5):
            x=10+j*12
            y=34+6*sin(t*3+j*1.55)
            oval(x,y,2+j,2+j,['997cd7','848cf3','9dbfff','f8f5d9','ffda5e'][j])
        shine(26,16+6*sin(t*2),5,'ffffd5')
        shine(52,51-3*cos(t*4),4,'febf69')
        star(72,34,26,.15*sin(4*t))
        return pic
    # Stepped reflections in an enamel cloud with two small thought dots.
    tones={'dali':('272451','a85773','fed468'),'aliu':('674383','de6d93','ffc783'),
          'laojiao':('132346','325dad','43bacc'),'xiaoman':('32205d','604992','48b99e')}
    a,b,c=tones[name]
    for x,y,r in [(51,104,7),(60,117,4)]:
        oval(x,y,r,r,'fffae0',2)
        box(x-2,y-2,3,3,'ffffff')
    lobes=[(37,62,34),(63,40,36),(99,40,31),(119,65,29),(87,72,25),(62,74,21)]
    for j,color in [(0,D),(3,'8d85c3'),(6,'fff5e0'),(10,'485082')]:
        for x,y,r in lobes:
            oval(x,y-(2 if j==6 else 0),r-j,r-j,color)
        box(40,42,78,54-j,color)
    mask=Image.new('L',pic.size)
    pen=ImageDraw.Draw(mask)
    for x,y,r in lobes:
        r-=11
        pen.ellipse((x-r,y-r,x+r,y+r),255)
    pen.rectangle((37,42,119,84),255)
    cloud=pic
    def rgb(v):return [int(v[k:k+2],16) for k in (0,2,4)]
    ramp=[tuple(round(np.interp(y,[12,65,85],s)) for s in zip(rgb(a),rgb(b),rgb(c))) for y in range(H)]
    pic=Image.new('RGBA',(W,H))
    d=ImageDraw.Draw(pic)
    for y in range(0,H,2):d.rectangle((0,y,W,y+1),ramp[y])
    for k,(x,y) in enumerate([(26,62),(37,50),(46,31),(59,28),(84,23),(106,29),(117,51),(127,61),(32,73),(106,70)]):
        shine(x,y,round(2.35+2.15*sin(t*2+k*4)),'fff6c1')
    if name=='dali':
        for k in range(2):
            x=round((t/(2*pi)*170+k*89)%170)-17
            y=18+k*8+int(x*.25)
            for j in range(6):box(x-3*j,y-j,3,2,'ebae83')
            shine(x,y,4,'fff7c4')
        for x,y,r in [(8,86,19),(32,88,17),(49,90,14),(115,86,15),(133,86,20)]:
            oval(x,y,r,r,'ffb27c')
            oval(x,y+5,r,r,'b66386')
        star(75+2*cos(t),52+4*sin(2*t),29,.15*cos(t*2))
    elif name=='aliu':
        # Pink glaze, rotating sprinkles, and a real hole through the dough.
        x,y=76+2*cos(t),54+4*sin(2*t)
        sky=pic.copy()
        oval(x,y+3,30,26,'c76838',3)
        oval(x,y,28,24,'ffbb61',2,'914337')
        oval(x,y-3,27,21,'fb70ab',2,'b3436d')
        for j in [-16,-6,8,18]:
            h=(12 if abs(j)>10 else 16)
            oval(x+j,y+h,4,4+2*cos(t*2+j),'fa70aa')
        oval(x,y-5,11,9,'a0465a')
        oval(x,y-3,9,7,'a45034',2)
        eye=Image.new('L',pic.size)
        ImageDraw.Draw(eye).ellipse((round(x-6),round(y-5),round(x+6),round(y+1)),255)
        pic.paste(sky,(0,0),eye)
        for j in range(13):
            u=j*2*pi/13+t
            sx=x+19*cos(u)
            sy=y+14*sin(u)-4
            d.line((round(sx),round(sy),round(sx+3*cos(j)),round(sy+3*sin(j))),
                   '#'+['ffe87a','9bfae3','ffecf4','9166ce'][j%4],3)
        shine(x-16,y-16,5,'fffbe9')
    elif name=='xiaoman':
        # Her repaired lamp flutters above the flowers and answers a wink.
        x,y=round(76+9*sin(t)),round(53+4*sin(2*t))
        for j in range(8):
            u=16+17*j+2*sin(t*2+j)
            v=81+5*cos(j*2)
            oval(u,v+5,16,10,'157772')
            for a in range(5):
                q=2*pi*a/5+.3*sin(t*2+j)
                oval(u+5*cos(q),v+5*sin(q),3,3,'ffc3e5' if j%2 else 'ffe277')
            oval(u,v,3,3,'ef8538',1)
        for side in (-1,1):
            flap=sin(9*t)
            u,v=x+side*23,y-4+7*flap
            oval(u,y+3,10,5,'65cdc0',2)
            oval(u,v,13,8+3*flap,'85eee1',2)
            oval(u+side*4,v-2,4,2,'f4ffde')
            u,v=x+side*14,y-22+2*sin(3*t+side)
            d.line((x+side*6,y-12,u,v),'#'+D,3)
            oval(u,v,4,4,'ffdb68',2)
        oval(x,y,18,16,'eb8636',3)
        oval(x,y-1,15,13,'ffe255')
        oval(x,y-1,12+2*sin(3*t),10+2*sin(3*t),'fff9b5')
        for side in (-1,1):
            u=x+6*side
            if side==-1 and 78<=i<=86:box(u-3,y,7,3,D)
            else:
                oval(u,y,2,3,D)
                box(u,y-2,2,1,'ffffff')
            oval(x+10*side,y+5,3,2,'ff9c59')
        d.line((x-3,y+4,x-2,y+6,x+2,y+6,x+3,y+4),'#933f38',2)
        oval(x,y-11,14,10,'9951c7',2)
        oval(x-2,y-12,10,7,'cf82eb')
        box(x-18,y-12,37,7,'bf74ed',2)
        shine(x-5,y-16,4,'fffaac')
        shine(122,53+4*cos(2*t),round(4-2*cos(t)),'fff8b1')
    else:
        # Midnight work site. A swinging hook delivers the crescent.
        for j in range(11):
            top=58+round(14*sin(j*4))
            x=j*13+7
            box(x,top,15,54,'18335c')
            for row in range(3):
                for k in range(2):
                    color='ffca71' if sin(j*13+row*19+k+2*t)>.06 else '3673a1'
                    box(x+3+6*k,top+5+row*9,3,4,color)
        box(45,36,6,47,'e5863d',1)
        box(33,33,71,5,'ffbd50',1)
        poly('ffb540',(36,33),(48,22),(95,33),(67,33),(48,27),(41,33))
        box(38,36,12,9,'ffe467',2)
        box(42,38,5,4,'66defc')
        x,y=87+6*sin(t),52+2*cos(t*2)
        d.line((88,36,round(x),round(y)),fill='#ffdeab',width=2)
        sky=pic.copy()
        oval(x,y,16,16,'ffb44f',2)
        oval(x-1,y-2,14,14,'fff195')
        mask2=Image.new('L',pic.size)
        ImageDraw.Draw(mask2).ellipse((round(x-4),round(y-20),round(x+21),round(y+5)),255)
        pic.paste(sky,(0,0),mask2)
        shine(x+13,y-6,5,'fff997')
    cloud.paste(pic,(0,0),mask)
    d=ImageDraw.Draw(cloud)
    shine(26,36,7,'fff9c6')
    shine(128,31,4,'fff9c6')
    return cloud

def pack():
    folder=res/'Dreams'
    bank=Bank(folder)
    data={}
    for name in ['dali','aliu','laojiao','spark','xiaoman']:
        data[name]=[bank.add(render(name,i),True) for i in range(0,144,3 if name=='spark' else 2)]
    bank.close()
    dump(folder/'tracks.json',data)
if __name__=='__main__':pack()
