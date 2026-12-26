"""A hand-drawn 320 px backdrop for the release film, never an app window."""
from functools import lru_cache
import math
import random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FONT='/System/Library/Fonts/STHeiti Medium.ttc'
MONO='/System/Library/Fonts/Menlo.ttc'


def colour(tones,phase):
    return tuple(bytes.fromhex(tones.split()[phase]))


def blend(x,y,t):
    return tuple(round(a+(b-a)*t) for a,b in zip(x,y))


@lru_cache(maxsize=9)
def daylight(phase,close):
    # The edge of the sill is at y=115 in both camera sizes.
    image=Image.new('RGB',(320,128))
    d=ImageDraw.Draw(image)
    rng=random.Random(463)
    def c(tones):return colour(tones,phase)
    sky=c('5795bc 716ba4 28295f')
    horizon=c('ffecc3 ffc48d a77b9a')
    haze=c('f7e8ca eca68d 815782')
    gleam=c('fff7d6 fff0b4 ffeca7')
    for y in range(96):
        colour1=blend(sky,horizon,min(1,y/79)**.84)
        d.line((0,y,319,y),colour1)
    sx,sy=(240,43) if phase!=2 else (237,40)
    for y in range(4,78):
        for x in range(sx-45,sx+46):
            dist=math.hypot(x-sx,y-sy)
            t=.27*max(0,1-dist/43)**2
            if t:d.point((x,y),blend(image.getpixel((x,y)),gleam,t))
    if phase==2:
        for _ in range(92):
            x=rng.randrange(315)
            y=rng.randrange(68)
            if (x-sx)**2+(y-sy)**2>160:
                d.point((x,y),blend(image.getpixel((x,y)),gleam,rng.uniform(.15,.73)))
    for dy in range(-10,11):
        dx=round(math.sqrt(104-dy*dy))
        for offset in range(-dx,dx+1):
            if phase<2 or (offset-5)**2+(dy+4)**2>93:
                d.point((sx+offset,sy+dy),gleam)
    for x,y,width in [(6,25,38),(64,48,49),(125,65,29),(194,29,25),(231,53,38),(288,41,29),(17,61,58)]:
        base=blend(image.getpixel((x,y)),gleam,.58 if phase<2 else .13)
        d.line((x,y,x+width,y),base)
        d.line((x-5,y+2,x+2,y+2),base)
        d.line((x+width-7,y+3,x+width+8,y+3),base)
        for k in range(5):
            span=rng.randint(3,7)
            u=x+width//4+(k-1)*width//7
            v=y-rng.randint(2,6)+abs(k-2)
            d.rectangle((u,v,u+span,y),base)
        d.line((x+2,y-1,x+width-4,y-1),base)
        d.line((x+4,y,x+width-7,y),blend(base,gleam,.24 if phase<2 else .06))
    # Headlands and an estuary. Keep the horizon quiet behind the faces.
    for layer in range(3):
        ink=[c('9fc5bd bf929e 655782'),c('7bb3b5 9b8194 514777'),c('65a6a7 726886 3e3c69')][layer]
        for x in range(320):
            end=88+layer*3
            t=layer*35
            top=68+6*layer-round(7*math.sin((x+t)/39)+2*math.cos((x+7*t)/11)+2*math.sin((x+2*t)/9))
            if layer==2:top-=rng.randrange(2)
            d.line((x,top,x,end),ink)
    sea=c('7bbfc2 b49099 4c4b74')
    d.rectangle((0,91,319,116),sea)
    for i in range(160):
        x,y=rng.randrange(320),rng.randrange(92,115)
        d.line((x,y,x+rng.randrange(2,12),y),blend(sea,gleam,rng.uniform(.15,.48)))
    for y in range(92,111,2):
        x=sx+rng.randint(-6,4)
        d.line((x-6,y,x+rng.randrange(3,11),y),blend(sea,gleam,.73))
    # Tiny tiled roofs, chimneys, an arched footbridge and lit windows.
    roof=c('8e7281 795670 3e315e')
    caps=c('d88d7a ca726e 635285')
    walls=c('f8dfb5 e7aa91 625076')
    shade=c('c4968a b67b84 54406a')
    trim=c('58678a 674867 363258')
    panes=c('688094 f9ce84 f5bd76')
    for x,y,w in [(-7,76,23),(13,72,15),(27,79,25),(49,82,15),(74,82,11),(86,85,17),
                  (209,82,16),(228,77,21),(247,81,14),(263,73,18),(280,69,17),(300,78,25)]:
        d.rectangle((x,y,x+w,97),walls)
        d.rectangle((x,y,x+w//3,97),shade)
        d.rectangle((x+4,y-6,x+6,y),roof)
        for j in range(5):
            d.line((x-2+j,y-j,x+w+2-j,y-j),caps if j>1 else roof)
        d.line((x-2,y+1,x+w+2,y+1),shade)
        for xx in range(x+2,x+w-1,5):
            for yy in range(y+4,94,6):
                d.rectangle((xx,yy,xx+1,yy+2),panes if phase==0 or rng.random()>.52 else trim)
                d.line((xx-1,yy+3,xx+2,yy+3),shade)
    for x in [118,145,172]:
        for xx in range(-13,14):
            t=round(math.sqrt(max(0,1-(xx/12)**2))*9)
            d.line((x+xx,95,x+xx,106-t),trim)
        d.line((x-13,94,x+13,94),shade)
        for xx in range(-13,14,5):d.line((x+xx,90,x+xx,94),trim)
        d.line((x-13,90,x+13,90),trim)
    tree=c('457882 695777 343660')
    leaf=c('76ad8e ac7778 464572')
    tip=c('b5cf80 deb06e 67649c')
    for x in [*range(0,116,5),*range(186,320,4)]:
        u=rng.randint(94,101)
        d.ellipse((x-8,u,x+7,u+15),tree)
        d.ellipse((x-7,u,x+4,u+9),leaf)
        d.line((x-5,u+1,x-2,u+1),tip)
        d.line((x-3,u,x,u),tip)
    for x in range(320):
        y=106+round(math.sin(.16*x)*1.4)-rng.randrange(3)
        d.line((x,y,x,114),tree)
    # Glazed panes diffuse the background slightly, leaving the set and
    # original transparent sprites at full contrast.
    image=Image.blend(image,Image.new('RGB',image.size,haze),.12 if phase==0 else .17)
    d=ImageDraw.Draw(image)
    frame=c('674c59 4f3b5c 252345')
    oak=c('bc7964 98605f 4e3a62')
    edge=c('fad394 f8ab80 92658a')
    sun=c('fff2bf fbd4a3 b78193')
    board=c('eab284 d28f70 755273')
    line=c('995961 8a4a57 412e56')
    def rect(x,y,u,v,fill):d.rectangle((x,y,u,v),fill)
    for x in [0,315]:
        rect(x,0,x+5,116,frame)
        rect(x+1,0,x+3,115,oak)
    for x in [52,264]:
        rect(x,0,x+3,113,frame)
        rect(x+1,0,x+2,113,oak)
        d.line((x+3,0,x+3,113),edge)
        d.line((x+4,0,x+4,105),sun)
        d.line((x+7,0,x+7,104),blend(sky,sun,.57))
    rect(0,0,319,3,frame)
    rect(0,3,319,4,oak)
    rect(0,5,319,5,edge)
    for x in [8,58,272]:
        for k in range(2):
            u=x+6*k
            shade=blend(sky,sun,.25+k*.025)
            d.line((u,27,u+11,8),shade,2 if k==1 else 1)
    rect(0,108,319,109,frame)
    rect(0,110,319,121,board)
    rect(0,110,319,110,sun)
    rect(0,111,319,111,edge)
    rect(0,117,319,118,edge)
    for y in [113,115,118]:
        for i in range(12):
            x=rng.randint(0,310)
            d.line((x,y,x+rng.randint(3,16),y),blend(board,oak,.55))
    rect(0,119,319,120,sun)
    rect(0,121,319,122,oak)
    rect(0,123,319,125,line)
    rect(0,126,319,127,frame)
    # One trailing vine and two enamel bells hang from the window frame.
    def sprig(x,y,direction,k):
        col=leaf if k%3 else tip
        d.polygon([(x,y),(x+3*direction,y-2),(x+7*direction,y-1),(x+7*direction,y+3),
                   (x+4*direction,y+6),(x+direction,y+3)],tree)
        d.polygon([(x,y),(x+4*direction,y-2),(x+6*direction,y-1),
                   (x+6*direction,y+2),(x+4*direction,y+4)],col)
        d.line((x+2*direction,y,x+4*direction,y+2),tree)
    for j,(x,end) in enumerate([(15,46),(25,28),(36,37)]):
        for y in range(0,end,6):
            u=x+round(2*math.sin(y/6+j))
            d.line((u,y,u+1,y+8),tree,2)
            sprig(u,y+3,(-1)**(j+y//6),j+y//6)
    for k,(x,y) in enumerate([(283,31),(302,46)]):
        d.line((x,0,x,y),frame)
        d.line((x+1,0,x+1,y-2),oak)
        rect(x-2,y-4,x+2,y-2,frame)
        for j in range(7):
            a=[1,2,3,4,4,4,5][j]
            d.line((x-a,y+j-2,x+a,y+j-2),frame)
            if j>0:d.line((x-a+1,y+j-2,x+a-1,y+j-2),c('ee9978 f09271 dd8977') if k==1 else c('ffc665 ffb868 f9ac5f'))
        d.line((x-5,y+5,x+5,y+5),frame)
        d.line((x-2,y+1,x-2,y+3),gleam)
        rect(x-1,y+6,x+1,y+7,frame)
        d.line((x,y+7,x,y+14),frame)
        rect(x-2,y+12,x+2,y+21,frame)
        rect(x-1,y+13,x+1,y+20,c('7bc7ba 6eb9b7 6c88ad'))
        d.line((x,y+14,x,y+16),sun)
    if close:
        # Still-life props only appear when the foreground is clear of actors.
        rect(8,114,46,115,oak)
        rect(17,95,36,114,frame)
        rect(18,96,35,112,c('db785c c3565c 8c4a6e'))
        rect(19,100,22,109,edge)
        rect(15,93,38,99,frame)
        rect(16,94,37,97,c('e89068 d66e67 a8667f'))
        for k in range(6):
            x=12+6*k
            y=[83,72,78,69,76,82][k]
            d.line((26,93,x,y),tree,2)
            sprig(x,y,1 if k%2 else -1,k)
            sprig((x+26)//2,(y+93)//2,1 if k%2==0 else -1,k+1)
        for x,y in [(15,75),(31,67),(41,81)]:
            for dx,dy in [(0,2),(2,0),(-2,0),(0,-2)]:
                rect(x+dx-1,y+dy-1,x+dx+1,y+dy+1,gleam)
            rect(x-1,y-1,x+1,y+1,c('ec895e da7a60 e69e61'))
        for x,y,tone in [(270,108,c('488794 47758d 475587')),(274,101,c('c65961 b24f57 8b4468'))]:
            rect(x,y,x+36,y+6,frame)
            rect(x+1,y+1,x+35,y+5,tone)
            rect(x+23,y+2,x+34,y+4,sun)
            d.line((x+5,y+1,x+5,y+5),gleam)
        mug=c('61b7bf 60a3b2 6382a5')
        d.ellipse((293,86,304,97),frame)
        d.ellipse((294,87,303,96),mug)
        d.ellipse((295,89,301,94),trim)
        rect(279,84,297,97,frame)
        rect(281,98,295,99,frame)
        rect(280,86,296,96,mug)
        rect(282,86,284,94,gleam)
        rect(280,85,296,85,sun)
        rect(281,97,295,97,mug)
        for x,y in [(287,80),(292,77)]:
            d.line([(x,y),(x-1,y-3),(x+1,y-5),(x,y-7)],gleam)
    return image.resize((1280,512),Image.Resampling.NEAREST)


def logo(canvas,words,center,top,scale=4):
    width=26*len(words)+12
    mask=Image.new('L',(width,37))
    ImageDraw.Draw(mask).text((width//2,17),words,font=ImageFont.truetype(FONT,26),fill=255,anchor='mm')
    mask=mask.point(lambda v:255 if v>110 else 0)
    contour=mask.filter(ImageFilter.MaxFilter(3))
    for m,fill,dx,dy in [(contour,'#242443',0,2),(contour,'#242443',0,0),
                         (mask,'#e48563',0,1),(mask,'#fff1bd',0,0)]:
        x=center-width*scale//2+dx*scale
        canvas.paste(fill,(x,top+dy*scale,x+width*scale,top+(37+dy)*scale),
                     m.resize((width*scale,37*scale),Image.Resampling.NEAREST))
