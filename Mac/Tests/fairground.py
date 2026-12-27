"""Pixel scenery behind the transparent work-film layers. No game state here."""
from functools import lru_cache
from math import cos, sin, tau
import random

from PIL import Image, ImageDraw


def mix(a,b,u):
    return tuple(round(x*(1-u)+y*u) for x,y in zip(bytes.fromhex(a),bytes.fromhex(b)))


@lru_cache(maxsize=6)
def vista(phase):
    dusk=phase>=2
    sky,glow,light,haze,trees,deep,wheel,rail=[
        ('509fbe','fbe7b6','fff7cd','aebba4','658d93','4b6a7f','70919a','ffe9aa'),
        ('a286b9','ffcb93','ffedb8','b58295','745e89','514268','8d6c91','f5ad75'),
        ('343569','f18c8b','fff2bb','975486','533e73','34345a','9f718e','d48179'),
        ('16254a','79619c','ffebae','614275','413463','252749','836089','957088')
    ][phase]
    rng=random.Random(817)
    base=Image.new('RGB',(320,138))
    paint=ImageDraw.Draw(base)
    for y in range(138):
        paint.line((0,y,319,y),mix(sky,glow,min(1,y/105)**.85))
    if dusk:
        for _ in range(90):
            x,y=rng.randrange(320),rng.randrange(65)
            paint.point((x,y),mix(sky,light,rng.random()*.68+.1))
    for r,t in ((18,.24),(16,.4),(13,.89)):
        paint.ellipse((242-r,32-r,242+r,32+r),fill=mix(sky,light,t))
    if phase==3:
        for y in range(16,41):
            for x in range(232,264):
                if (x-247)**2+(y-26)**2<=12**2:
                    paint.point((x,y),mix(sky,glow,(y/105)**.85))
    for x in range(320):
        y=round(80+sin(x/21)*6+cos(x/13)*3+sin(x/5))
        paint.line((x,y,x,113),'#'+haze)
    for x in range(-6,320,7):
        r=rng.randint(4,12)
        y=rng.randint(92,98)
        paint.ellipse((x-r,y-r,x+r,y+r),fill='#'+trees)
    mask=Image.new('RGBA',base.size)
    d=ImageDraw.Draw(mask)
    for x in range(-5,335,17):
        y=rng.randint(91,105)
        d.rectangle((x-4,y,x+14,127),'#'+deep)
        if x%3:
            d.rectangle((x+6,y-4,x+9,y),'#'+deep)
        for u in range(x-1,x+13,5):
            for v in range(y+3,123,5):
                if rng.random()<.34:
                    d.rectangle((u,v,u+1,v+1),'#'+(light if dusk else haze))
    for x,y,r in [(6,69,29),(301,84,37),(257,98,22)]:
        d.rectangle((x-r,y+16,x+r,128),'#'+deep)
        d.line((x,y-11,x,y),'#'+deep)
        d.polygon([(x+1,y-11),(x+9,y-8),(x+1,y-5)],fill='#'+rail)
        for j in range(6):
            a=x-r+round(2*r*j/6)
            b=x-r+round(2*r*(j+1)/6)
            hue=rail if j%2 else wheel
            d.polygon([(x,y),(a,y+16),(b,y+16)],fill='#'+hue)
            d.rectangle((a,y+16,b-1,y+18),'#'+hue)
            if dusk:
                d.point((a+2,y+19),'#'+light)
    # The ground line matches the unscaled stage. Keep feet and prop
    # shadows above the lip, including the cart's final braking pose.
    for y,c in [(126,rail),(127,light),(128,'bd806f'),(129,'7e5265'),(130,deep),(133,'21223f')]:
        d.rectangle((0,y,319,137),'#'+c)
    for x in range(0,320,23):
        d.line((x,126,x-3,129),'#'+deep)
        d.rectangle((x+3,131,x+4,131),'#'+wheel)
    for x in range(320):
        y=round(4+13*abs(sin((x+7)*tau/286)))
        d.point((x,y),'#'+deep)
        if x%13==5:
            d.rectangle((x,y+1,x+1,y+2),'#'+deep)
            d.rectangle((x-1,y+3,x+2,y+5),'#'+(light if dusk else rail))
            d.point((x,y+4),'#fff7d5')
    return base,mask,'#'+wheel,'#'+rail,'#'+light


def midway(phase,tick):
    base,mask,iron,rim,spark=vista(phase)
    image=base.copy()
    draw=ImageDraw.Draw(image)
    cx,cy,r=88,69,42
    for x in (cx-16,cx+16):
        draw.line((cx,cy,x,103),iron,3)
    for size,col in [(r-1,iron),(r-4,rim),(r//2,iron)]:
        draw.ellipse((cx-size,cy-size,cx+size,cy+size),outline=col)
    for i in range(14):
        theta=tau*(i/14+tick/(60*56))
        x=cx+round(cos(theta)*r)
        y=cy+round(sin(theta)*r)
        draw.line((cx,cy,x,y),iron)
        draw.line((x,y,x,y+4),iron)
        draw.rectangle((x-3,y+3,x+3,y+7),iron)
        draw.rectangle((x-2,y+4,x+2,y+5),spark if i%2 else rim)
        draw.point((x,y),spark)
    draw.ellipse((cx-4,cy-4,cx+4,cy+4),fill=rim,outline=iron)
    draw.rectangle((cx-1,cy-1,cx+1,cy+1),spark)
    image.paste(mask,mask=mask)
    return image.resize((1280,552),Image.Resampling.NEAREST)
