"""Pixel backdrop for the offscreen cards film. The app keeps its alpha."""
from functools import lru_cache
from math import sin
import random

from PIL import Image, ImageDraw

from station import tint


def roofs(d,x,y,w,wall,tiles,eave):
    d.rectangle((x-w,y,x+w,y+8),wall)
    d.polygon([(x-w-3,y-1),(x-w+1,y-1),(x-w+6,y-5),(x+w-6,y-5),
               (x+w-1,y-1),(x+w+3,y-1),(x+w+1,y+1),(x-w-1,y+1)],tiles)
    d.line((x-w-3,y-2,x-w+1,y-2,x-w+6,y-6,x+w-6,y-6,x+w-1,y-2,x+w+3,y-2),eave)
    for dx in range(4,w*2-1,5):
        d.rectangle((x-w+dx,y+3,x-w+dx+2,y+6),'#ffda9e')


@lru_cache(maxsize=3)
def terrace(phase):
    zenith,horizon,peak,far,near,wall,water,glint=[
        ('358899','fae7ae','#9cccb4','#649a99','#35717a','#448384','#81c2b7','#cde3b0'),
        ('875e89','ffc581','#cf8a81','#9a6580','#574366','#815672','#ac7891','#ffbf8f'),
        ('192745','826cac','#62568e','#484877','#2b325a','#454775','#48568b','#a49ec9')
    ][phase]
    image=Image.new('RGB',(320,138))
    d=ImageDraw.Draw(image)
    rng=random.Random(15)
    for y in range(85):
        d.line((0,y,319,y),tint(zenith,horizon,(y//3*3)/84))
    if phase==2:
        for _ in range(85):
            d.point((rng.randrange(320),rng.randrange(42)),'#caaccc')
    x=(119,222,211)[phase]
    y=(29,48,29)[phase]
    d.ellipse((x-13,y-13,x+13,y+13),'#ffd59e')
    d.ellipse((x-12,y-12,x+12,y+12),'#fff1c9')
    for dx,dy,w in [(-19,5,21),(-21,8,10),(5,-6,14),(15,-4,12)]:
        d.line((x+dx,y+dy,x+dx+w,y+dy),glint)
    for k,colour in enumerate((peak,far)):
        pos=-10
        while pos<344:
            t=rng.randrange(36,67)+k*13
            w=rng.randrange(10,26)
            d.polygon([(pos-w,86),(pos-w//2,t+6),(pos-2,t),(pos+6,t+2),
                       (pos+w//2,t+11),(pos+w+4,86)],colour)
            pos+=rng.randrange(10,30)
    for j in range(40):
        px=rng.randrange(320)
        if 131<px<195:
            continue
        y=rng.randrange(63,83)
        d.rectangle((px,y,px+14,86),wall)
        roofs(d,px+7,y,8,wall,near,far)
    d.rectangle((70,57,93,85),wall)
    d.rectangle((77,74,85,84),near)
    d.line((70,69,93,69),glint)
    for level in range(4):
        roofs(d,81,59-level*8,16-level*2,wall,near,glint)
    d.line((81,31,81,20),near)
    d.line((80,24,82,24),glint)
    # A low bridge with a semicircular opening over the far bank.
    d.pieslice((97,68,227,121),180,360,near)
    d.pieslice((120,74,204,114),180,360,far)
    d.rectangle((0,85,319,128),water)
    for _ in range(170):
        x=rng.randrange(320)
        y=rng.randrange(85,116)
        d.line((x,y,x+rng.randrange(2,13),y),rng.choice((far,glint)))
    return image


def lantern(d,x,y):
    d.line((x,0,x,y-10),'#281f38',2)
    d.rectangle((x-4,y-12,x+4,y+12),'#392239')
    d.line((x-3,y-11,x+3,y-11),'#efa75e')
    d.ellipse((x-9,y-10,x+9,y+10),'#592736')
    d.ellipse((x-8,y-9,x+8,y+9),'#c74040')
    d.ellipse((x-5,y-9,x+5,y+9),'#fa7741')
    d.ellipse((x-2,y-9,x+2,y+9),'#ffd26c')
    for dy in (-7,6):
        d.line((x-6,y+dy,x+6,y+dy),'#9e3431')
    d.line((x-4,y+11,x+4,y+11),'#efa75e')
    d.line((x,y+12,x,y+17),'#922f3c')
    d.rectangle((x-1,y+16,x+1,y+19),'#ed5742')
    d.point((x,y+16),'#f8c96a')


def teahouse(phase,tick):
    image=terrace(phase).copy()
    d=ImageDraw.Draw(image)
    # An awning and woodwork frame the playing surface without covering it.
    wood='#382339'
    d.rectangle((0,0,319,3),wood)
    for x in range(0,328,8):
        d.rectangle((x,0,x+5,5),'#20324b')
        d.line((x,5,x+5,5),'#5c5572')
        d.line((x,0,x,4),'#504c64')
    for i in range(18):
        x=(i*53+tick//9)%325-3
        y=88+i*7%19
        w=2+round(2*sin(tick/30+i))
        d.line((x,y,x+w,y),'#ffe4a2')
    boat=(tick//8)%384-31
    y=93+round(sin(tick/27))
    d.polygon([(boat-16,y),(boat+15,y),(boat+12,y+3),(boat-11,y+3)],wood)
    d.pieslice((boat-9,y-8,boat+8,y+7),180,360,'#865064')
    d.rectangle((boat-6,y-5,boat-3,y-1),'#ffd28e')
    d.rectangle((boat+1,y-5,boat+4,y-1),'#ffd28e')
    d.line((boat-19,y+4,boat+11,y+4),'#ffdb99')
    for s in (-1,1):
        px=160+s*154
        d.rectangle((px-6,3,px+5,130),wood)
        d.rectangle((px-3,5,px+2,126),'#85404b')
        d.line((px-s*3,7,px-s*3,123),'#c36849')
        for y in (9,13,112,123):
            d.rectangle((px-7,y,px+6,y+3),'#49243c')
            d.line((px-6,y+1,px+6,y+1),'#d79762')
        for dx in (103,132):
            x=160+dx*s+round(1.5*sin(tick/59+dx+s))
            lantern(d,x,19 if dx==103 else 29)
        x=160+146*s
        d.polygon([(x+8*s,2),(x-22*s,2),(x+8*s,18)],wood)
    # Leave open space between the rails so movement reads at 1x as well.
    for x in range(17,319,24):
        d.rectangle((x-2,111,x+2,130),wood)
        d.rectangle((x-3,109,x+3,111),'#94515b')
        d.line((x-2,109,x+2,109),'#f6af70')
    d.rectangle((0,113,319,116),'#5c2d45')
    d.line((0,113,319,113),'#b46654')
    d.rectangle((0,128,319,137),'#67384a')
    for y,c in enumerate(['#ffd88a','#f8be78','#be6751','#b25947',wood,'#935056']):
        d.line((0,128+y,319,128+y),c)
    for x in range(-4,320,27):
        d.line((x,128,x-3,131),'#914c4b')
        d.rectangle((x+1,135,x+12,135),'#ad6662')
    return image.resize((1280,552),Image.Resampling.NEAREST)
