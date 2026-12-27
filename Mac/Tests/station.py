"""Pixel-art cable station for the film. The live stage stays transparent."""
from functools import lru_cache
from math import sin
import random

from PIL import Image, ImageDraw


def tint(a,b,amount):
    return tuple(round(i+(j-i)*amount) for i,j in zip(bytes.fromhex(a),bytes.fromhex(b)))


@lru_cache(maxsize=3)
def mountain(phase):
    sky,glow,snow,rock,wall,shadow,trees=[
        ('3978a8','fff0bd','#ffd7b0','#bc9195','#946984','#5d5876','#40516c'),
        ('534e8c','ffaf89','#f5a793','#986985','#805475','#51436b','#393e63'),
        ('172346','6579a6','#8e9cc3','#53648a','#46577c','#2e4166','#21314d'),
    ][phase]
    rng=random.Random(71)
    image=Image.new('RGB',(320,138))
    d=ImageDraw.Draw(image)
    for y in range(82):
        d.line((0,y,319,y),tint(sky,glow,(y//3*3)/81))
    if phase:
        for _ in range(52):
            x,y=rng.randrange(320),rng.randrange(55)
            d.point((x,y),'#f1c6ad' if phase==1 else '#c0dbed')
        d.ellipse((240,17,259,36),'#fff6cc')
        d.ellipse((240,17,255,31),tint(sky,glow,0.24))
    else:
        d.ellipse((49,21,76,48),'#ffefc0')
        d.ellipse((52,24,73,45),'#fff6d8')
        d.rectangle((32,39,89,40),'#ffdbb2')
    for x,y,w in [(-12,41,57),(50,55,56),(309,36,58),(122,29,61),(213,44,67),(280,56,56)]:
        d.polygon([(x-w,93),(x-w//3,y+18),(x,y),(x+w,93)],rock)
        d.polygon([(x-w,93),(x-w//3,y+18),(x,y),(x-13,y+27),(x+2,y+17),(x-9,93)],wall)
        d.polygon([(x-w//3,y+18),(x,y),(x+24,y+22),(x+9,y+14),
                   (x+12,y+23),(x,y+12),(x-7,y+17),(x-5,y+9)],snow)
    for y in [99,111]:
        for x in range(-10,329,13):
            t=y-rng.randrange(11,25)
            d.rectangle((x,t,x+12,y),shadow)
            d.polygon([(x-2,t),(x+5,t-7),(x+14,t)],wall)
            d.line((x-2,t,x+5,t-7,x+14,t),snow,2)
            for dx in [2,8]:
                if rng.random()<0.55:
                    d.rectangle((x+dx,t+4,x+dx+2,t+6),'#ffcc85')
    for x in range(-3,327,6):
        y=rng.randrange(82,107)
        d.rectangle((x,y,x+1,125),trees)
        for i in range(4):
            top=y+i*6
            d.polygon([(x,top),(x-4-i,top+9+i),(x+4+i,top+9+i)],trees)
    d.rectangle((0,113,319,137),trees)
    # Warm windows in a covered platform and a lantern at either end.
    for flip in [False,True]:
        x=312 if flip else 7
        d.rectangle((x-1,68,x+1,131),'#202a44')
        d.rectangle((x-3,59,x+3,68),'#402b4e')
        d.rectangle((x-2,60,x+2,66),'#ffad5f')
        d.rectangle((x-1,60,x+1,65),'#fff8be')
        d.polygon([(x-5,59),(x,55),(x+5,59)],'#2f3352')
        d.line((x-5,58,x,54,x+5,58),'#dee0ec',2)
    d.rectangle((0,131,319,137),'#303451')
    d.rectangle((0,130,319,131),'#dae3ed')
    d.line((0,132,319,132),'#8499b9')
    for x in range(2,320,20):
        d.line((x,134,x+11,134),'#eca968')
        d.line((x-1,135,x-3,137),'#212840')
    cable=[(x,round(6+16*(1-(x/160-1)**2))) for x in range(320)]
    d.line(cable,'#2d3653')
    return image


def station(phase,tick):
    image=mountain(phase).copy()
    d=ImageDraw.Draw(image)
    for k in range(3):
        x=(tick//5+k*136)%408-40
        y=round(6+16*(1-(x/160-1)**2))
        d.rectangle((x-2,y-1,x+2,y+1),'#273451')
        d.line((x,y+1,x+round(sin(tick/50)),y+6),'#243451')
        d.rounded_rectangle((x-9,y+5,x+9,y+19),3,'#273451')
        d.rectangle((x-8,y+8,x+8,y+16),'#c84546')
        d.rectangle((x-7,y+8,x+7,y+13),'#ffcd79' if phase else '#a5d8e1')
        for offset in (-4,0,4):
            d.line((x+offset,y+8,x+offset,y+13),'#47516a')
        d.line((x-7,y+15,x+7,y+15),'#ffe9c2')
        d.line((x-6,y+5,x+6,y+5),'#dbe7ed')
    for i in range(38+phase*14):
        x=(i*97+round(5*sin(0.022*tick+i)))%320
        y=(i*i*7+tick//(5+i%5))%130
        d.point((x,y),'#c3d6eb' if i%3 else '#ffefd1')
    return image.resize((1280,552),Image.Resampling.NEAREST)
