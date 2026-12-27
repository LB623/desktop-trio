"""Ink, highlights and occlusion for the orthographic Blender performance.
All paths are authored here at final desktop size. No photos or flattened character art.
"""
import json,math,os,sys
from math import sin,cos,pi,atan2,hypot,degrees
from pathlib import Path
import numpy as np
import skia as sk
from PIL import Image
from performance import FPS,N,pose,mix,ease
from functools import lru_cache
INK='16122e'
SHADOW='251d3a'
SKIN='ffb46e'
@lru_cache(None)
def rgba(h): return int(h,16)|(0xff000000 if len(h)==6 else 0)
def paint(h,sw=0):
    p=sk.Paint(Color=rgba(h),AntiAlias=True)
    if sw:
        p.setStyle(sk.Paint.kStroke_Style)
        p.setStrokeWidth(sw)
        p.setStrokeJoin(sk.Paint.kRound_Join)
        p.setStrokeCap(sk.Paint.kRound_Cap)
    return p
def draw(s,h,sw=0,edge=INK):
    if h: ctx.drawPath(s,paint(h))
    if sw:ctx.drawPath(s,paint(edge,sw))
def path(h,v,sw=0,edge=INK):
    p=sk.Path()
    p.moveTo(v[0],v[1])
    for pt in v[2:]:
        if len(pt)==2:p.lineTo(*pt)
        elif len(pt)==4:p.quadTo(*pt)
        else:p.cubicTo(*pt)
    if h:p.close()
    draw(p,h,sw,edge)
def line(h,w,*v):path(None,v,w,h)
def poly(h,*v,sw=0,edge=INK):path(h,v,sw,edge)
def oval(h,x,y,w,r=None,sw=0,edge=INK):
    if r is None:r=w
    s=sk.Path()
    s.addOval(sk.Rect.MakeLTRB(x-w,y-r,x+w,y+r))
    draw(s,h,sw,edge)
def box(h,x,y,w,r,rad=0,sw=0,edge=INK):
    s=sk.Path()
    s.addRoundRect(sk.Rect.MakeXYWH(x,y,w,r),rad,rad)
    draw(s,h,sw,edge)
def move(x,y,r=0,w=1,h=1):
    ctx.save()
    ctx.translate(x,y)
    if r:ctx.rotate(r)
    if w!=1 or h!=1:ctx.scale(w,h)
def end():ctx.restore()
def link(a,b):return degrees(atan2(a[0]-b[0],b[1]-a[1]))
def helmet(s):
    move(-1,-.48+s['helmet'],2.35+.6*s['turn'])
    # The rear rim and the shaded inside of the bill
    path('312138',[-29,10,(-18,-12,28,-18,32,-7),(35,-1,32,0,29,0),(28,-6,22,-8,9,-6),(-8,-2,-20,9,-27,15),(-30,16,-31,13,-29,10)],1.8)
    # Dome
    path('f19911',[-28,9,(-31,-6,-20,-21,-7,-22),(8,-29,22,-19,25,-10),(25,-7),(-5,-4)],2.05)
    poly('ffc526',-26,2,(-26,-10,-14,-22,-4,-21),(11,-24,19,-17,21,-12),(-12,-3))
    poly('ffe870',-26,-3,(-21,-18,-7,-22,-1,-21),(-5,-19),(-18,-15,-23,-6))
    poly('ffef99',-19,-12,(-11,-22,0,-23,11,-21),(8,-19),(-4,-22,-14,-14))
    poly('ffe993',-14,-11,(-14,-15,-10,-17,-9,-14),(-9,-12),(-11,-13))
    box('fffbe0',-13,-14,2,2)
    # Stepped central ridge
    path('d77611',[-15,-19,(-12,-25,-4,-27,3,-25),(9,-24,14,-17,15,-11),(5,-9),(-1,-19,-7,-21,-15,-19)],1.45)
    path('ffc328',[-13,-20,(-8,-25,-1,-25,3,-24),(8,-23,12,-16,13,-12),(7,-11),(3,-18,-5,-23,-13,-20)])
    poly('fff195',-11,-22,(-3,-26,1,-21,5,-20),(8,-15),(6,-15),(-1,-23,-7,-22))
    line('d77713',1,-19,-4,(-18,-2))
    line('e58a10',1.1,-17,-6,(-15,-3))
    # Visor, curved both across the forehead and in depth
    path('e88709',[-30,10,(-22,0,-9,-8,7,-11),(21,-14,28,-13,32,-8),(35,-5,33,-2,31,-1),(28,-7,21,-8,9,-6),(-9,-3,-22,7,-28,14),(-30,14,-31,12,-30,10)],1.82)
    path('ffbc1d',[-29,10,(-16,-4,2,-9,16,-11),(26,-12,29,-10,31,-7),(26,-9,19,-10,6,-7),(-12,-3,-21,5,-29,12)])
    line('fff59e',1.48,-26,7,(-8,-8,15,-14,25,-10))
    line('fffadd',1.3,-8,-3,(4,-7))
    end()

def eye(x,y,f,blink,look,brow,ex,pupil=True):
    move(x,y,0, .8 if f else 1,1)
    h=1-.91*blink
    move(0,0,0,1,h)
    oval('fff2cf',0,0,7.65,5.65,.92)
    poly('f5dab7',-7,0,(-6,-5,2,-8,6,-2),(-1,-4,-6,-1))
    oval('fff6dd',.4,.45,6.55,4.42)
    px=4.25-1.03*look+.64*ex
    py=-.72+look*3.26
    if pupil:
        oval(INK,px,py,2.05,2.34)
        box('ffffec',px-.15,py-1.9,.86,.83)
    end()
    if blink>.52:line(INK,1.2,-7,.1,(-2,2.2,4,1,7,-.25))
    move(0,-4.3-1.32*brow,(-1 if f else 1)*(9-17*brow),-1 if f else 1,1)
    poly(INK,-10,-.2,(-3,-3.6,4,-1.8,7,-.2),(7,2.52),(3,2.43),(-4,-.2,-10,1.1),sw=.7)
    end()
    end()
def face(head,s):
    move(*head,s['pitch'])
    # Cheek, square chin and the silhouette of the sideburn
    path('de7047',[-23,9,(-27,-4,-19,-18,1,-18),(17,-18,23,-12,25,-.8),(30,1,34,6,34,14),(34,21,29,23,22,24),(12,26,-6,25,-11,24),(-17,23,-20,20,-21,17),(-26,17,-29,11,-23,9)],2.05)
    poly(SKIN,-19,11,(-19,-2,-12,-12,8,-12),(22,-12,23,-5,24,.5),(29,2,32.7,6,32.8,13),(33,19,28,21,22,22),(8,24,-11,24,-15,20))
    path('ffbf7d',[-6,7,(9,6,30,1,31,10),(32,15,31,18,29,19),(25,17,21,16,9,18),(1,20,-6,17,-6,7)])
    path('ec8349',[-17,0,(-10,-13,7,-11,17,-11),(19,-10),(4,-9,-11,-2,-17,3)])
    for x,y in [(-8,20),(-7,17),(-3,21),(1,18),(4,21),(8,19),(13,21),(18,18),(22,20),(26,17),(29,15),(23,15)]:
        box('ed9357',x,y,1.36,1.27)
    path('292642',[-23,11,(-26,0,-24,-8,-13,-14),(-3,-13),(-17,-6,-13,4,-11,9),(-15,10),(-20,11)],1.54)
    path('403651',[-23,3,(-21,-6,-14,-7,-12,-8),(-17,-5,-20,-3,-19,2)])
    move(-20,11)
    path(SKIN,[2,5,(-8,8,-10,-5,-3,-6),(.3,-7,3,-4,4,-1),(4,3)],1.8)
    oval(SKIN,3,2,2.8,3.1)
    path('d86d3a',[-4,1,(-5,-5,1,-4,1,1.9),(-2,3)])
    line('ffcb83',1.1,-5,-2,(-4,-4,-2,-4))
    end()
    turn=s['turn']
    move(1.25*turn,.98)
    for f in [1,0]:
        eye(18.55 if f else .25,-.94 if f else .38,f,s['blink'],s['look'],s['brow']*(.46 if f else 1),s['alert'],s.get('pupil',True))
    oval('f08249',11.98,4.45,3.83,2.36)
    oval('ff9e5b',12,3.7,3.36,2.26)
    oval('ffd291',11.6,3.2,1.35,.78)
    for x in (-10,-7.5,-5):line('f4794d',1.42,x,7,(x+1.8,8.55))
    m=s['mouth']
    move(14,12.3+.52*s['brow'],1.7*s['brow'])
    if s.get('smile',0) > 0:
        smile=s['smile']
        line(INK,1.54,-8,2-2*smile,(-3,-1+5*smile,5,-2.5+6*smile,9,-1.4))
    elif m>.03:
        path('fff4d2',[-8,2,(-4,-2,5,-4,10,0),(10,1+2*m),(-1,1+1.2*m,-8,2+2*m)],1.24)
        for i in (-4,1,5):line('ac7c67',.61,i,.1,(i-.4,1.4*m))
    else:
        line(INK,1.54,-8,2,(-3,-1,5,-2.5,9,-1.4))
        line('ffc689',1,-4,3,(4,1))
    end()
    end()
    helmet(s)
    end()

def leg(b,s,k):
    a,j=b[k+'Thigh']
    e,_=b[k+'Boot']
    far=k=='far'
    base='2f3668' if far else '37488a'
    shadow='232549' if far else '242d60'
    def seg(from_,to,w,h,edge=None):
        line(h,w,*from_,to)
    # Joined trousers, a compressed knee crease and rolled cuff.
    for h,w in [(INK,20.2),(shadow,17.1)]:
        seg((a[0],a[1]+.98),j,w-2,h)
        seg(j,(e[0],e[1]-5.1),w-3,h)
    seg((a[0]+1,a[1]-.22),(j[0]+1,j[1]-.8),14.56,base)
    seg((j[0]+1,j[1]-.3),(e[0]+1,e[1]-4.1),11.75,base)
    line('465da0' if not far else '364279',2.4,j[0]+1,j[1]-5,(j[0]+5,j[1]-4,j[0]+6,j[1]-.5))
    line(shadow,1.65,j[0]-6,j[1]-2,(j[0]-2,j[1]-1.5))
    move(*e,s[k+'Roll'])
    path('562c34',[-9,-6,(4,-7),(4,-3),(11,-3,15,0,14,5.3),(-9,5.3),(-10,1,-10,-3,-9,-6)],1.95)
    path('854433' if not far else '6c3536',[-7,-4,(2,-4),(3,-2),(10,-2,13,.4,12,3.4),(-6,3.4)])
    path('ac6140' if not far else '874835',[4,2,(5,-1,10,-2,11,2)])
    box('d98d56' if not far else 'a2694e',8,.23,2.4,1)
    box('251931',-9,3.04,23,2.42,.35)
    box('49293a',-7.56,3.73,7,.82)
    end()
    move(*e,link(j,e)*.23+s[k+'Roll']*.71)
    path(shadow,[-9,-6,(7,-6),(8,-1.75),(-2,-.2,-9,-2)],1.3)
    line(base,1.5,-7,-4.61,(5,-3.95))
    end()

def body(b,s):
    root,shoulder=b['spine']
    move(*root,s['lean']*.81)
    path('e6bc8d',[-20,-2,(-25,-15,-21,-27,-12,-29),(12,-29),(19,-28,24,-10,20,-2),(5,4,-9,5,-20,-2)],2.14)
    poly('ffedc3',-20,-9,(-23,-21,-17,-28,-12,-27),(12,-27),(20,-20,19,-14,19,-11))
    path('222757',[-22,-12,(-11,-9,10,-15,21,-13),(23,-6,22,.5,18,3),(4,9,-14,7,-22,2)],1.83)
    path('394987',[-21,-10,(-6,-8,11,-12,20,-11),(22,-5,19,2,14,2),(-1,5,-20,4,-21,-1)])
    move(3.7*s['turn']+1.25*s['sway'],0)
    for i in [-1,1]:
        path('242951',[i*16,-28,(i*9.5,-29),(i*9,-16),(i*12,-12),(i*15,-16)],1.53)
        line('47528b',1.85,i*12,-26,(i*12,-19))
    path('364581',[-15,-16,(0,-15,15,-17),(19,-6,19,1,12,3),(-2,4,-14,4,-16,.2)],1.27,'25264e')
    path('3e4e8e',[-6,-10,(8,-10),(8,-3,6,-1,2,-1),(-4,-1,-6,-4,-6,-10)],1.17,'283467')
    line('5367ab',1.13,-4.8,-8.65,(6,-8.9))
    for i in [-1,1]:
        box('efe1cd',i*12-3.9,-19,7.8,7.52,1.25,1.64)
        box('22192f',i*12-1.72,-17.1,3.5,3.7,.5)
        box('fff6d4',i*12-3.1,-18.25,3.2,1)
    end()
    # Tool pouch at the belt stays independent of the swinging arm.
    move(-16,-.55,10+s['sway']*5)
    path('b46524',[-6,-4,(6,-4),(5,8),(-5,8)],1.68)
    box('e79529',-4.5,-2.5,8.5,8.63,1)
    path('ffc553',[-5,-4,(5,-4),(4,0),(-.5,2,-5,0)],1.17,'663327')
    box('654030',-1.67,-.25,3.35,3.32,.5,.83)
    box('ffd682',-.86,0,1.7,1.36)
    end()
    end()

def arm(b,s,k):
    a,j=b[k+'Sleeve']
    w=b[k+'Hand'][0]
    far=k=='far'
    skin='df854b' if far else SKIN
    hi='f49d5f' if far else 'ffca82'
    length=hypot(w[0]-j[0],w[1]-j[1])
    reach=s['reach']
    move(*j,link(j,w))
    oval(INK,0,1,8.72,8.5)
    path(skin,[-7.5,.15,(-8,length*.43,-6.3,length-1,-5.5,length+2),(5.6,length+1),(8.4,length*.18,7,.62),(6,-9,-5,-9,-7.5,.15)],1.8)
    line(hi,2.5,4.7,.1,(5.66,length*.3,4.23,length-.65))
    line('e8874a',1.68,-5.81,.13,(-6.9,length*.4,-4.46,length*.72,-4.35,length-.4))
    line('dc763f',.89,2.12,1.1,(4,1.9,3.4,5.2))
    end()
    L=hypot(j[0]-a[0],j[1]-a[1])
    move(*a,link(a,j))
    path('d19869',[-11.13,L-2,(-13,.1,-11,-10,.56,-10),(11,-10,12,.8,10.23,L-2),(3,L-6,-5,L-5,-11.13,L-2)],1.89)
    poly('f4d6aa' if far else 'fff0ce',-9,L-5,(-12,-3,-6,-9,1,-9),(9,-8,10,-2,9,L-4),(4,L-10,-5,L-7,-9,L-5))
    poly('ffe4bc' if far else 'fff9dd',1,-8,(5,-7,9,-4,8,L-6),(5,L-8),(6,-3,4,-6,1,-8))
    path('deb58b',[-11,L-4,(-7,L-10,6,L-11,10.2,L-4),(11,L+.62),(5,L-4,-6,L-4,-10.1,L+.62)],1.65)
    path('ffefcd',[-9,L-4,(-4,L-10,7,L-8,9,L-4),(9,L-2),(1,L-6,-6,L-4,-9,L-2)])
    end()
    # Fingers uncurl during the reach, then fold over the steel crossbar.
    g=s['grip']
    move(*w,(-9+5*s['sway'])*(1-reach)+(-47 if far else -39)*reach)
    d=3.6*sin(reach*pi)+1.15*(reach-g)
    path(skin,[-6.1,-3,(-8.1,2,-6.64,6.5,-4.22,7.85+d),(-2,9+d,0,8.45+d,1,7.85+d),(3.22,8.31+d,5,7.33+d,5.23,6+d),(7.5,5.45+d,7.5,2.42+d,7.22,.63),(7,-6.58,1.1,-8.8,-3.6,-7)],1.71)
    path(skin,[-5.88,-4.5,(-5.15,-7.65,3.93,-7.5,5.13,-3.73),(5.63,2),(-5.68,2)])
    path(hi,[-.76,-4.1,(3,-5.76,6,-1.56,5.42,1.18),(3.72,.2,.89,.2,-.76,-4.1)])
    for i in [0,1]:
        u=-.72+i*3.88
        line('c2603b',1.11,u,5.22+d,(u+1.33,6+d,u+1.23,7.48+d-i*.89))
    q=1.22*(reach-g)
    path(skin,[3,-3,(10,-3-q,10,1.3-q,7.17,2.3-q),(5.54,2.92-q,4.39,1.15,3.31,.7)],1.17,'9f4535')
    line(INK,1.48,6.82,-2.48,(9.55,-1.66-q,9.82,1-q,7.45,2.18))
    line('ffdc97',1.02,5.44,-1.45,(7.31,-1.11))
    if reach>.45 and not far:
        # The palm caps the handle. Individual fingers rotate down over its front.
        sn=ease((reach-.45)/.55)
        move(1,2.9,-2+37*g,sn,sn)
        for j in [-1,0,1]:
            move(3.51*j,1.1-abs(j)*.87,(1-g)*j*-10)
            box('cf6840',-2,-1.1,4.48,6.23-1.52*g,1.94,1.09,INK)
            box(SKIN,-1.73,-2.36,3.72,5.6-1.38*g,1.55)
            box('ffd68b',-.83,-2,1.47,1.28,.54)
            end()
        end()
    end()

def draw_worker(b,s,*,shadow=True):
    if shadow:
        (x,y),_=b['spine']
        oval('36201831',x+1,97,30,3.6)
        for k in ['far','near']:
            foot=b[k+'Boot'][0]
            oval('58201831',foot[0]+1,98-(k=='far'),13-s[k+'Lift']*.58,1.57)
    arm(b,s,'far')
    leg(b,s,'far')
    leg(b,s,'near')
    body(b,s)
    arm(b,s,'near')
    face(b['head'][0],s)
    # A small double-take in the graphic language of A.
    if s['alert']>.04:
        f=s['alert']
        x,y=b['head'][0]
        move(x+34,y-16,-8,f,f)
        poly('ffbf17',-1,-2,(0,-12),(6,-10),(2,-2),sw=1.77)
        poly('ffac11',5,1,(12,-5),(15,.1),(6.5,4),sw=1.71)
        box('fff1a3',1,-10,2,3)
        end()

def crate(shadow=True):
    if shadow:
        oval('50201831',244,97.8,51.2,2.86)
    path('5f3032',[202,67,(212,59),(290,59),(295,65),(295,93),(285,98),(202,98)],2)
    path('e49643',[203,67,(212,60),(289,60),(283,67)])
    poly('ffcc72',205,66,(213,60),(285,60),(281,64))
    path('925034',[284,68,(293.9,63),(294,92),(284,96)],1.16)
    poly('d27a38',287,70,(292,67),(292,90),(287,93))
    box('b66032',204,68,79,28,.66)
    box('f1a650',205,68,78,3)
    box('d98941',208,72,71,20)
    for y in [73,82,91]:
        line('a24c2b',.89,207,y,(279,y))
        line('ffb65b',.94,208,y+1.18,(278,y+1.18))
    for u,v in [(216,78),(263,87),(255,80),(242,75),(229,89),(223,76),(255,89),(211,86)]:
        line('be6c35',.9,u,v,(u+4,v),(u+6.3,v-1))
    for x in [204,275]:
        box('e99540',x,68,8,28,1,1.23,'833b2b')
        box('ffc263',x+.75,69,1.65,25)
    for x in [221,257]:
        poly('ffeca9',x,68,(x+8,60),(x+15,60),(x+7,68))
        box('f8cd8c',x,68,7,27)
        box('ffe2a5',x,68,1.54,27)
        for y in [72,81,90]:
            line('db9753',.83,x+1,y,(x+5,y-3))
    for x in [203,274]:
        for y in [67,90]:
            box('3b3446',x,y,10,7,1.32,1.46)
            box('827781',x+1,y+1,8,3)
            box('e0c5a0',x+2,y+1,3,1.1)
            oval('241d32',x+6,y+3.8,1.29)
    # Two upward arrows in a shipping stencil.
    for x in (236,245):
        poly('853f2d',x,80,(x+3.6,75),(x+7,80),(x+5.07,80),(x+5.07,86),(x+2,86),(x+2,80))
    box('853f2d',235,87,18,1.65)
    box('45303a',201,74,7,14,1.57,1.36)
    box('796670',202.12,75,4,.97)
    box('46394b',180.45,80.36,24.49,7.1,2.36,1.74)
    box('9c8990',181,81.3,21,2.4,1)
    box('fff5c9',181,81.6,19.4,.92)
    box('6f6169',179.1,79.4,4.91,10.4,1.4,1.25)
    box('ffdd95',180.26,80.8,2.45,1.66)
    box('d7ae80',180.26,86.8,2.45,1.65)
    box('513445',290,77.6,11,6,1.3,1.61)
    box('93808a',291,78.8,9,1.63)
    box('4b3846',299,77,3.11,7,1,1.3)

class _Capture:
    # Rasterize through the original canvas so that command recording never
    # changes the RGBA reference, its hit map, or deduplication of frame IDs.
    def __init__(self,canvas,record):
        self.canvas,self.record=canvas,record

    def __getattr__(self,name):
        draw,record=getattr(self.canvas,name),getattr(self.record,name)
        def both(*args,**kwargs):
            record(*args,**kwargs)
            return draw(*args,**kwargs)
        setattr(self,name,both)
        return both


def render(dims,left,subject,*,max_height=204):
    global ctx
    scale=4
    surf=sk.Surface(dims*scale,102*scale)
    ctx=surf.getCanvas()
    ctx.clear(sk.ColorTRANSPARENT)
    recorder=None
    if os.environ.get('TRIO_PICTURES')=='1':
        recorder=sk.PictureRecorder()
        ctx=_Capture(ctx,recorder.beginRecording(dims*scale,2*max_height))
    ctx.scale(scale,scale)
    ctx.translate(-left,0)
    subject()
    if recorder:
        ctx=surf.getCanvas()
    im=surf.makeImageSnapshot().toarray(colorType=sk.ColorType.kRGBA_8888_ColorType,alphaType=sk.AlphaType.kUnpremul_AlphaType)
    im=Image.fromarray(im)
    # Nearest-grid outlines with a subpixel coverage fringe for Retina motion.
    fine=im.resize((dims*2,204),Image.Resampling.BOX)
    rough=im.resize((dims,102),Image.Resampling.BOX).resize((dims*2,204),Image.Resampling.NEAREST)
    # A coarser interior palette, clean edges and individually inked pixels.
    # Reconstruct small blocks from centre samples, keeping a little motion coverage
    # at their boundaries so the smallest glints do not strobe.
    pixel=im.resize((dims,102),Image.Resampling.NEAREST).resize((dims*2,204),Image.Resampling.NEAREST)
    arr=np.asarray(Image.blend(Image.blend(rough,pixel,.71),fine,.42)).copy()
    a=arr[:,:,3]
    edge=(a>115)&(a<255)
    a[edge]=np.minimum(255,1.52*a[edge]-68)
    a[a<112]=(a[a<112]*.82).astype(np.uint8)
    arr[:,:,:3]=((arr[:,:,:3]//8)*8+4)
    image=Image.fromarray(arr)
    if recorder:
        # Some actions continue below the cell. Their renderer still builds
        # the original pixels from two crops, but one tall recording suffices.
        height=image.height
        if max_height>height and (box:=image.getbbox()) and box[3]==height:
            height=max_height
        picture=recorder.finishRecordingAsPictureWithCull(sk.Rect.MakeWH(2*image.width,2*height))
        # PIL crops carry info forward. Keep an unmodified source for exact
        # crop verification, including the RGB values at zero opacity.
        image.info['trio_picture']=(picture,image.copy())
    return image


def extend_picture(top,joined):
    if 'trio_picture' in top.info:
        picture,_=top.info['trio_picture']
        assert picture.cullRect().height()==2*joined.height
        joined.info['trio_picture']=(picture,joined.copy())


def compose_picture(image,layers,clear=False):
    # The PIL result remains the exact target. The packer corrects the
    # small antialiasing differences at layer seams and reflected edges.
    if not layers or any('trio_picture' not in part.info for part,_,_ in layers):
        return
    recorder=sk.PictureRecorder()
    canvas=recorder.beginRecording(2*image.width,2*image.height)
    for part,(x,y),flip in layers:
        picture,_=part.info['trio_picture']
        canvas.save()
        canvas.translate(2*(x+part.width if flip else x),2*y)
        if flip:
            canvas.scale(-1,1)
        picture.playback(canvas)
        canvas.restore()
    image.info['trio_picture']=(recorder.finishRecordingAsPicture(),image.copy())
    image.info['trio_clear']=clear


def frame(i,bake=None):
    s,b=bake[i] if bake else pose(i/FPS)
    b={k:(tuple(p[:2]),tuple(q[:2])) for k,(p,q) in b.items()}
    left=round(b['spine'][0][0]-52)
    return render(128,left,lambda:draw_worker(b,s)),left*2
def prop():return render(132,174,crate)
def demo(indices,name,bake=None):
    grid=Image.new('RGB',(612*2,204*((len(indices)+1)//2)),'#ded4c7')
    boxsprite=prop()
    for k,i in enumerate(indices):
        img=Image.new('RGBA',(612,204),['#f8ebd7','#7f94bf','#6b9a86','#3a3c52'][k%4])
        img.alpha_composite(boxsprite,(348,0))
        a,x=frame(i,bake)
        img.alpha_composite(a,(x,0))
        grid.paste(img,(k%2*612,k//2*204))
    grid.save(name)
if __name__=='__main__':
    demo([19,39,59,74,111,154,183,199,214,251,295,399],sys.argv[1])
