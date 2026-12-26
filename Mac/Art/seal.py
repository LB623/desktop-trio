"""泡泡, a young spotted seal. Pose and contacts are in desktop points."""
from dataclasses import dataclass, fields
from math import atan2, cos, degrees, pi, radians, sin, hypot

import ink as p
from performance import curve, ease, mix, sat

ID = 'seal'
NAME = '泡泡'
TRICK = '顶出一颗星'
SHADOW = (80, 54, .2)
INK = '191937'


@dataclass
class Seal:
    # Hip stays over the belly. The skull, tail stock and paddles articulate
    # separately, even while the face is down between the foreflippers.
    hip: float = 0
    rise: float = 0
    cx: float = 44.4
    cy: float = 51.4
    roll: float = -4
    yaw: float = .47
    up: float = 0
    press: float = 0
    tail: float = 0
    spread: float = 0
    curl: float = 0
    wave: float = 0
    clap: float = 0
    loose: float = 0
    gaze: float = 0
    look: float = 0
    lid: float = 0
    wink: float = 0
    brow: float = 0
    smile: float = 0
    mouth: float = 0
    pout: float = 0
    puff: float = 0
    twitch: float = 0
    # Bubbles and stars use their own transforms. Nothing is baked onto a face.
    bubble: float = 0
    squash: float = 0
    star: float = 0
    spin: float = 0
    sx: float = 0
    sy: float = 0
    spark: float = 0
    pop: float = 0
    blink: float = 0
    love: float = 0


def _tail(a):
    # Two hind paddles, with the thinner one fanning out behind the other.
    x,y = 23.8+.24*a.hip+a.loose,84-a.rise
    p.move(x,y,a.tail)
    p.move(0,0,a.spread)
    p.path('5277bf',[1,0,(-6,-2,-10,-10,-12,-17),(-15,-25,-10,-28,-5,-23),
            (0,-19,2,-10,1,0)],1.85,INK)
    p.poly('7ccde9',-1,-7,(-5,-9,-12,-21,-10,-23),(-7,-24,-3,-18,-2,-13))
    p.line('bff7fb',1.4,-8.9,-21.6,(-8.1,-19.5))
    p.line('3f5c9c',1.13,-6.6,-16.7,(-4.4,-12.2,-3.9,-8.5))
    p.end()
    p.move(0,0,-.5*a.spread)
    p.path('5783c9',[3,-2,(-1,-8,-10,-15,-15,-15),(-23,-16,-19,-6,-14,-3),
            (-9,1,-3,2,2,1)],2,INK)
    p.poly('93e3f3',-17,-12,(-15,-16,-7,-10,-3,-5),(-5,-3,-14,-5,-17,-12))
    p.poly('d6ffff',-16,-11,(-15.8,-14,-12,-12,-10,-10))
    p.line('4669a8',1.3,-14,-7.3,(-11,-4.4,-6,-3))
    p.end()
    p.end()


def _body(a):
    # The upper back follows the neck. The weight-bearing surface stays flat.
    g = 93.9-a.rise
    hip = 37+a.hip
    x = a.cx
    y = min(g-15,a.cy+5)
    side = 1+.063*a.press-.085*a.loose
    left,right = hip-24*side,hip+26*side
    p.path('6284c9',[left,g-10,(left-3,g-22,left+6,g-30,x-16,y),
            (x-8,y-4,x+10,y-7,x+15,y+2),(right+1,g-27,right+6,g-8,right-3,g-4),
            (right-7,g-1,right-12,g,hip+8,g),(hip-6,g),(left+8,g,left+2,g-4,left,g-10)],2.06,INK)
    p.poly('9dddf2',left+1,g-11,(left,g-23,left+7,g-29,x-15,y),
           (x+13,y),(right+1,g-27,right+4,g-8,right-6,g-5),
           (right-12,g-2,hip-13,g+1,left+1,g-11))
    p.poly('d7f8fb',left+4,g-20,(left+7,g-28,x-14,y-2,x-12,y-2),
           (x-4,y+10),(left+12,g-21,left+7,g-14),(left+7,g-19))
    # Broken ice-blue rosettes along the haunch.
    for dx,dy,r in [(6,-14,2.2),(10,-20,2.7),(13,-14,1.5),(5,-9,1.15)]:
        p.oval('679ad4',left+dx,g+dy,r,r*.8)
    p.poly('b9d7f2',x-15,y,(x+13,y),(right+3,g-22,right+3,g-9,right-6,g-5),
           (right-12,g-1,hip-5,g,hip-10,g-5),(hip-15,g-11,hip-10,g-17,x-15,y))
    p.poly('f6fcff',x-13,y+1,(x+11,y),(right,g-23,right+2,g-10,right-6,g-7),
           (right-13,g-3,hip-3,g-2,hip-8,g-7),(hip-11,g-11,hip-7,g-20,x-13,y+1))
    p.poly('c5e5f3',x-15,y+4,(x+15,y+3),(x+14,y+18,x-5,y+17,x-14,y+11))
    p.line('ffffff',2.1,hip+2,g-10,(hip+1,g-13,hip+2,g-16))
    for u,v,s in [(0,0,1.4),(-2.2,3.1,1),(2.5,1.7,.86)]:
        p.oval('a8d8ee',hip-2+u,g-10+v,s,s*.8)


def _flipper(a,sign):
    near = sign<0
    shoulder = (29.8 if near else 56.9)+.54*a.hip+.25*(a.cx-44)
    root = 75.4+.15*(a.cy-51)-a.rise-.7*a.loose
    tx = (18.8 if near else 65.7)+a.hip*.45+sign*a.press*1.6
    ty = 88.8-a.rise
    # While held aloft the tips swing freely below the belly.
    tx = mix(tx,40+sign*13+1.23*a.hip,a.loose)
    ty += a.loose*5
    if not near:
        tx = mix(tx,68.9+.12*a.hip,a.wave)
        ty = mix(ty,61-a.rise*.35,a.wave)
    length = hypot(tx-shoulder,ty-root)
    angle = degrees(atan2(shoulder-tx,ty-root))
    if a.clap:
        # Sweep around each shoulder, not straight through it. Bend the wrist
        # briefly to clear the floor halfway from support to a clap.
        shoulder = mix(shoulder,22.7 if near else 59,a.clap)
        root = mix(root,79.4,a.clap)
        angle = mix(angle,sign*101,a.clap)
        tilt = radians(angle)
        floor = (88.8-root)/max(.12,cos(tilt))
        reach = (abs(shoulder-40.85)-4.85)/max(.12,sign*sin(tilt))
        length = min(mix(length,13.8,a.clap),floor,reach)
    p.move(shoulder,root,angle,1 if near else -1,1)
    d = length
    p.path('6599d4',[-5,-2,(-8,2,-7,d-2,-4.4,d+1.7),(-2.4,d+5.3,2.8,d+5.7,5,d+1.3),
            (7,d-2,8,1,5,-2),(2,-5,-2,-5,-5,-2)],1.92,INK)
    p.poly('b8edf6',-5,1,(-4,-4,4,-4,5,1),(6,5,5,d-1,3,d+1.6),
           (0,d+3.6,-4,d-2,-5,1))
    p.poly('efffff',-3,-1,(1,-4,4,-1,4.2,2.5),(3,6,1,8,.8,9),(.8,4,-.1,2,-3,-1))
    for x in (-1.5,1.6):
        p.line('537cb5',1.09,x-.2,d+1.9,(x,d-.4))
    p.oval('8bcaed',-2.2,3.7,1.65,1.4)
    p.end()


def _skull(a):
    # Springy wet forelock, swept to one side like a small wave.
    p.move(-5,-17,a.curl)
    p.path('64a7d4',[-5,2,(-13,0,-12,-6,-8,-8),(-7,-4,-5,-6,-4,-5),
            (-6,-12,5,-14,7,-8),(3,-10,1,-7,3,-5),(8,-1,3,4,-5,2)],1.82,INK)
    p.poly('a1f6fa',-8,-4,(-5,-2,-4,-5,-2,-3),(-4,-9,2,-11,4,-9),
           (0,-9,-1,-6,1,-2),(-4,0,-6,-1,-8,-4))
    p.line('ffffff',1.35,-2,-6.5,(-1.8,-8.4,.7,-9.1))
    p.end()
    p.path('6598d0',[-26,1,(-25,-12,-16,-20,-2,-20),(15,-21,24,-14,25,-2),
           (29,4,27,14,19,17),(12,21,0,22,-12,20),(-24,19,-31,10,-26,1)],1.95,INK)
    p.poly('a5e5f4',-25,2,(-24,-12,-12,-19,-1,-19),(14,-19,22,-13,24,-2),
           (29,6,24,15,14,16),(4,20,-15,19,-21,14),(-25,10,-27,5,-25,2))
    p.poly('e5fdff',-23,-4,(-18,-16,-5,-19,5,-17),(17,-17,22,-8,21,-5),
           (15,-11,11,-11,5,-13),(-3,-14,-9,-13,-13,-10))
    p.line('ffffff',1.9,-14,-13,(-10,-16,-4,-17))
    p.box('ffffff',-18,-11,2,2)
    p.move(3.4*a.yaw,-1.6*a.up)
    p.path('c2ddf0',[-24,5,(-20,0,-20,-11,-10,-11),(-5,-11,-3,-9,1,-9),
           (7,-11,11,-14,17,-10),(20,-8,21,-2,24,1),(27,7,22,15,15,17),
           (7,21,-8,21,-17,17),(-23,14,-27,10,-24,5)])
    p.poly('fffdf3',-23,5,(-18,-1,-19,-10,-10,-10),(-6,-10,-2,-8,1,-8),
           (7,-10,12,-13,16,-9),(20,-6,20,-1,23,2),(26,7,20,14,14,15),
           (5,18,-9,18,-16,14),(-21,12,-25,8,-23,5))
    p.end()
    for x,y,r in [(-18.3,-6.9,1.8),(-20.6,-3,1.3),(-14,-9,1.1)]:
        p.oval('629acf',x+.8*a.yaw,y,r,r*.88)


def _eye(a,sign):
    side = a.yaw*sign
    lid = max(a.lid,a.wink if sign>0 else 0)
    w = 1-.14*max(side,0)
    x = 6.5*a.yaw+sign*(11.65-1.5*a.yaw*a.yaw+1.14*a.up)
    y = -.7-5.12*a.up-.55*side
    p.move(x,y,0,w,1)
    # Cheek hatching remains visible through a squeeze or a wink.
    p.move(4.9*sign,6.45-.25*a.up,sign*5)
    p.oval('ffa2a2',0,0,4.2+.6*a.puff,2.25)
    p.oval('ffc4b6',-.4,-.38,3.5,1.5)
    for off in (-1.6,.65):
        p.line('f67386',1.08,off,-.7,(off+.64,.75))
    p.end()
    p.move(0,-7.3-1.18*a.brow+lid,sign*(6+14*a.pout))
    p.line('4d6c95',1.53,-2.45,.4,(-.7,-1.2,1.6,-.67,2.5,.25))
    p.end()
    if lid<.73:
        p.move(0,.4*lid,0,1,1-.94*lid)
        p.oval('4a628d',0,.2,5.3,5.66)
        p.oval('fbffff',0,.25,4.86,5.25)
        px,py = 1.54*a.gaze-.35*sign-.68*a.pout*sign,1.15*a.look-.81*a.up
        p.move(px,py)
        p.oval(INK,0,0,4.28,5.02)
        p.poly('39559b',-3.4,1.7,(-1.2,3,1.6,3,3.6,.8),(3.2,5.1,-2.3,5.5,-3.4,1.7))
        p.line('63e2f6',1.13,-1,3.5,(.9,3.7,2.15,2.6))
        p.oval('ffffff',-1.36,-1.89,1.64,1.73)
        p.box('e9ffff',1.33,-.87,1.4,1.48)
        p.end()
        p.end()
    else:
        arch=(2.6-5.6*a.smile)*ease((lid-.67)/.33)
        p.line(INK,1.9,-4.4,.2,(-2.2,arch,2.2,arch,4.4,.2))
    p.end()


def _snout(a):
    return a.yaw*(9.7-2.7*a.up),3.45-12.6*a.up


def _face(a):
    mx,my = _snout(a)
    p.move(mx,my)
    # Fan the whiskers behind the two rounded muzzle pads.
    for sign in (-1,1):
        p.move(0,0,0,sign,1)
        span = 22.8-sign*4.9*a.yaw
        for height,dy in [(4,2.9),(5.35,7.1),(6.6,11.8)]:
            v=(6,height+2*a.up,(11,height+9.3*a.up,span,dy+7.8*a.up+a.twitch))
            p.line('b4edffff',1.82,*v)
            p.line('34436a',1.04,*v)
        p.end()
    if a.mouth>.015:
        p.move(0,4.3,0,1,a.mouth)
        p.path('53234b',[-6,-1,(1,-5,3,-2,5.9,-1),
               (5.8,8,1,9,-.6,8.8),(-4.6,8.5,-6.2,3,-6,-1)],1.6,INK)
        p.poly('f97785',-4.4,5,(-2.4,3.1,.9,3.1,3.3,5.8),
               (1.5,8.9,-2.2,8.5,-4.4,5))
        p.end()
    for sign in (-1,1):
        p.move(0,0,0,sign,1)
        p.oval('d9d7e1',4.4,2.83,4.93+.85*a.puff,3.84+.92*a.puff)
        p.oval('ffffff',4.5,2,4.9+.83*a.puff,3.73+.87*a.puff)
        for x,y in [(4.4,2.6),(6.8,1.9),(6.13,4.04)]:
            p.oval('8c8297',x,y,.65)
        p.line(INK,1.39,0,.6,(0,5.9,4.8,7,6.04,4.1-1.37*a.smile+2.44*a.pout))
        p.end()
    p.path(INK,[-3.66,-.87,(-3.47,-3,3.54,-3.1,3.76,-.98),
           (3.66,.36,1.22,2.48,.13,2.57),(-1.27,2.4,-3.42,.36,-3.66,-.87)])
    p.line('7794b8',1.15,-1.7,-1.16,(-.7,-1.42,.55,-1.42))
    p.end()


def _params(a):
    return 1+.053*a.press, 1-.09*a.press


def _nose(a):
    mx,my = _snout(a)
    w,h = _params(a)
    u,v=mx*w,(my-2)*h
    r=radians(a.roll)
    return a.cx+cos(r)*u-sin(r)*v,a.cy+sin(r)*u+cos(r)*v


def _draw(a):
    _tail(a)
    _body(a)
    _flipper(a,1)
    _flipper(a,-1)
    p.move(a.cx,a.cy,a.roll,*_params(a))
    _skull(a)
    _eye(a,-1)
    _eye(a,1)
    _face(a)
    p.end()
    _effects(a)


def _render(a):
    return p.render(80,0,lambda:_draw(a))


def _bubble(a):
    # Thin iridescent film. The centre stays translucent over a light or dark desk.
    p.move(a.sx,a.sy,0,a.bubble*(1+.29*a.squash)/10,a.bubble*(1-.41*a.squash)/10)
    p.oval('8165dfed',0,0,9.65,9.65,1.6,'2a446d')
    p.oval(None,0,0,8.4,8.4,1.31,'9fffff')
    p.line('919afa',1.65,-6,5.9,(.8,12,7.9,6,8.25,2.2))
    p.line('ffc3e7',1.6,.5,8,(4.25,8,6.56,5.08))
    p.line('fffff2',1.48,-7.25,-.3,(-6.71,-5.59,-2.6,-7.7,-.45,-7.23))
    p.oval('ffffff',-4.7,-4.7,1.84,1.54)
    p.oval('edffff',3.5,-6.3,1.1,1.14)
    p.box('ffffff',4.52,3,1.31,1.31)
    p.end()


def _starfish(a):
    size=a.star/10
    p.move(a.sx,a.sy,a.spin,size*(1+.2*a.squash),size*(1-.25*a.squash))
    p.path('ee8337',[-2.7,-3.4,(-.7,-12.2,1.9,-11.7,3.15,-3.56),
           (12.2,-4.46,12,0,4.73,2.57),(8.12,11.75,3.38,10.47,.26,5.57),
           (-5.94,12.52,-8.19,9.22,-4.6,2.96),(-12.8,-.54,-11.5,-4.9,-2.7,-3.4)],1.83,'502342')
    p.poly('ffcf40',-2.1,-3,(0,-11.9,1.9,-8,2.56,-2.5),
           (10.9,-4.08,11.13,-1.6,4,1.2),(7,9,3.57,8,.2,3.80),
           (-5.4,9,-6.45,8,-3.67,1.47),(-10.5,-1,-11.45,-3.54,-2.1,-3))
    p.line('fff48e',1.36,-6.92,-1.9,(-1.57,-2.18),(-.14,-6.21))
    p.box('ffffff',-.93,-5.3,1.56,1.5)
    if a.star>4.65:
        p.oval(INK,-2.42,.05,.94,1.57)
        if a.blink>.7:
            p.line(INK,1.37,3.17,-.95,(1.7,-.2),(3.3,.58))
        else:
            p.oval(INK,2.36,.05,.94,1.57-.75*a.blink)
        p.line('a84b42',1,-.81,1.8,(-.17,2.95,.95,1.7))
    p.end()


def _glint(x,y,size,pink=False):
    p.move(x,y,0,size,size)
    p.poly('ff8a87' if pink else 'ffe457',0,-4.4,(1.1,-1.2),(3.8,0),(1.1,1.2),
           (0,4.4),(-1.1,1.2),(-3.8,0),(-1.1,-1.2),sw=.95,edge='503457')
    p.box('ffffed',-.68,-1.23,1.25,2.1)
    p.end()


def _effects(a):
    if a.bubble>.075:
        _bubble(a)
    if a.star>.1:
        _starfish(a)
    if a.spark>.01:
        for i,(dx,dy) in enumerate(((-16,-3),(18,1),(-12,11),(12,10))):
            size=a.spark*(1 if i<2 else .62)
            _glint(a.sx+dx*a.pop,a.sy+dy*a.pop,size,i==3)
        for dx,dy in [(-18,5),(14,-6),(-9,-8)]:
            p.oval('8ef9ff',a.sx+dx*a.pop,a.sy+dy*a.pop,1.5*a.spark,1.55*a.spark,.9*a.spark,'244969')
    if a.love>.01:
        p.move(a.sx,a.sy,11,a.love,a.love)
        p.path('fb668a',[0,5.1,(-10,-1,-3,-8,0,-3.52),(3,-8,10,-1,0,5.1)],1.1,'512545')
        p.line('ffdeb8',1.24,-3.28,-1.8,(-2.63,-2.96,-1.66,-3))
        p.end()


def _idle(f):
    t=2*pi*f/180
    c=lambda *k:curve(f,*k)
    breath=.5-.5*cos(t)
    return Seal(cy=51.4-.84*breath,roll=-4+.72*sin(t),
                tail=c(0,0,96,0,110,7,120,-2,135,2,153,0),spread=1.35*sin(t),
                gaze=c(0,0,70,0,82,-.62,93,-.62,101,0),
                lid=c(0,0,42,0,47,1,49,1,55,0),
                twitch=c(0,0,111,0,117,-1.1,122,.64,129,0),curl=2*sin(t))


def _look(f):
    c=lambda *k:curve(f,*k)
    focus=c(0,0,6,0,18,1,27,.9,46,.95,62,-.04,71,0)
    return Seal(hip=focus*1.65,cx=44.4+1.17*focus,cy=51.4-6.21*focus,
                roll=-4-7*focus,yaw=.47+.43*focus,up=.33*focus,
                tail=c(0,0,11,-2,25,8,38,3,51,5,64,-2,71,0),
                curl=c(0,0,10,0,16,-12,24,5,35,0,57,8,68,0),
                gaze=c(0,0,2,0,8,1.05,34,1,40,.72,47,1,57,-.18,69,0),
                look=c(0,0,4,0,11,-.59,28,-.42,40,.14,46,-.1,66,0),
                brow=.81*focus,lid=c(0,0,50,0,55,1,61,0),
                pout=c(0,0,14,0,22,.57,43,.35,56,0))


def _tap(f):
    c=lambda *k:curve(f,*k)
    roll=c(0,-4,6,6,19,-22,26,-19,38,5,50,-6,59,-4)
    greet=c(0,0,5,0,14,1,23,.91,31,1,46,0)
    a=Seal(hip=c(0,0,8,1,20,-3,37,1.55,51,-.54,59,0),
           cx=c(0,44.4,6,45,20,37,26,37.8,39,45.7,51,44,59,44.4),
           cy=c(0,51.4,7,59,13,49,23,54,34,46.7,43,53.7,59,51.4),
           roll=roll,yaw=c(0,.47,13,.15,24,.06,41,.54,59,.47),
           press=c(0,0,7,.9,14,0,25,.32,36,0,44,.22,59,0),
           tail=c(0,0,9,8,20,3,27,11,41,-2,51,2,59,0),
           spread=-5*greet,curl=c(0,0,8,-10,18,14,28,3,38,-8,47,4,59,0),
           wave=greet,smile=c(0,0,5,.65,14,1,38,1,56,0),
           lid=c(0,0,5,1,25,1,33,0),wink=c(0,0,8,1,35,1,43,0),
           mouth=c(0,0,8,.35,16,1,23,.9,30,.98,43,.37,54,0),
           twitch=c(0,0,11,1.4,19,-1,30,1,45,0))
    a.love=c(0,0,13,0,22,1.14,27,.91,35,.93,44,0)
    a.sx=c(0,63,15,63.5,24,68.7,40,63,45,63)
    a.sy=c(0,51,13,46,22,30,32,21,44,13)
    return a


def _trick_pose(f):
    c=lambda *k:curve(f,*k)
    return Seal(hip=c(0,0,56,-.5,70,1.4,93,-1,112,-.6,129,.6,161,.9,189,-1,215,0),
        cx=c(0,44.4,22,44,46,45,66,45.6,92,40.5,106,39.6,115,40,143,44.7,161,45.4,184,42,199,45,215,44.4),
        cy=c(0,51.4,13,54.6,35,50,45,48,58,60.2,66,45.5,70,41,83,49.8,
             97,48.1,101,44,105,47,110,57.7,116,45.7,120,40.5,138,49.8,150,46.4,
             158,49.3,162,55,169,50,179,53,187,47.1,200,53,215,51.4),
        roll=c(0,-4,26,-8,52,-3,72,-11,93,4,111,-1,131,-5,151,-11,167,5,179,4,191,-11,205,-2,215,-4),
        yaw=c(0,.47,38,.38,65,.49,95,-.13,109,-.04,137,.24,160,.38,179,.28,195,.55,215,.47),
        up=c(0,0,14,0,38,.8,58,.81,67,1,83,.86,103,1,110,.78,118,1,133,.76,159,.92,170,.67,187,.82,211,0),
        press=c(0,0,12,.53,32,0,50,.09,58,.94,67,-.2,78,0,106,.08,110,1,117,-.19,125,0,162,.67,173,0,182,.2,189,0,215,0),
        tail=c(0,0,24,3,42,-2,58,9,73,-2,88,2,109,11,124,-2,151,4,162,7,180,1,196,7,215,0),
        curl=c(0,0,22,-5,40,6,61,-6,71,9,89,0,110,-10,122,14,144,2,161,-8,171,8,181,0,197,8,215,0),
        clap=c(0,0,126,0,137,1,139,1,146,.45,150,.52,161,0),
        gaze=c(0,0,26,-.26,42,.16,67,.14,82,-.73,103,0,121,.66,138,.11,158,.1,166,-.5,178,-.37,193,.7,208,0),
        look=c(0,0,15,.55,32,-.66,68,-.7,83,-1,108,-.46,133,-1,161,-.3,175,-.18,195,-1,206,0),
        brow=c(0,0,17,-.37,39,.8,57,-.32,70,.8,87,.57,110,-.6,128,1,152,.84,161,-.29,172,.96,191,.68,215,0),
        lid=c(0,0,6,0,13,1,21,0,58,0,64,1,71,0,103,0,109,.58,114,.61,119,0,156,0,161,1,165,1,171,0,191,0,197,1,202,1,209,0),
        smile=c(0,0,63,0,69,.7,90,.15,107,0,125,1,146,.96,157,.08,182,.15,192,1,206,.66,215,0),
        mouth=c(0,0,9,.35,16,0,68,0,76,.67,96,0,119,0,130,1,152,.79,160,0,185,0,193,.8,205,.24,215,0),
        puff=c(0,0,16,1,33,.87,47,.19,55,0),
        pout=c(0,0,15,.78,30,.86,48,.34,60,0,158,0,167,.96,182,.72,191,0),
        twitch=c(0,0,55,0,62,1,71,0,106,0,112,1.2,119,0,166,0,171,1.2,178,-.9,184,.96,191,0))


def _contact(a):
    x,y=_nose(a)
    return x,y-a.bubble*(1-.41*a.squash)+.55


def _trick(f):
    c=lambda *k:curve(f,*k)
    a=_trick_pose(f)
    if not 16<f<209:
        return a
    radius=8.8
    a.bubble=c(0,0,16,0,26,4.7,36,7.25,45,8.92,56,8.6,66,radius,
               119,radius,126,9,130,11.6,133,0)
    a.squash=c(0,0,45,0,51,-.16,59,.77,68,0,73,-.18,87,0,105,0,109,.94,
               119,0,123,-.12,129,0,159,0,162,.77,168,-.18,174,0)
    a.star=c(0,0,22,0,36,2.88,51,2.7,85,4.26,105,3.7,118,4,130,5.1,137,9.6,
             146,8.7,167,8.6,186,8.65,192,6,200,0)
    a.spin=c(0,-15,40,6,67,-23,93,17,119,-18,145,23,158,14,166,19,175,6,183,15,193,69,201,114)
    a.blink=c(0,0,168,0,172,1,177,1,181,0)
    a.spark=c(0,0,127,0,133,1.16,141,.57,151,0,186,0,196,.91,208,0)
    a.pop=c(0,0,127,.4,137,1,151,1.3,186,.46,195,.9,208,1.3)
    nx,ny=_nose(a)
    a.sx,a.sy=_contact(a)
    rim=radius-.55
    foot=8.6
    # Ballistic arcs meet the moving tip exactly at the launch and catch.
    if 68<f<105:
        t=(f-68)/37
        launch=_nose(_trick_pose(68))
        catch=_nose(_trick_pose(105))
        a.sx=mix(launch[0],catch[0],t)
        a.sy=mix(launch[1],catch[1],t)-rim-13.1*4*t*(1-t)
    elif 119<f<159:
        t=(f-119)/40
        launch=_nose(_trick_pose(119))
        catch=_nose(_trick_pose(159))
        a.sx=mix(launch[0],catch[0]-2.5,t)+3.3*sin(pi*t)
        a.sy=mix(launch[1]-rim,catch[1]-foot,t)-12.3*4*t*(1-t)
    elif 159<=f<=187:
        a.sx=nx-2.5
        a.sy=ny-foot*(1-.25*a.squash)
    elif f>187:
        x,y=_nose(_trick_pose(187))
        t=(f-187)/22
        a.sx=x-2.5+9*t
        a.sy=y-foot-14*t*(2-t)
    return a


def _carry(f):
    t=2*pi*f/72
    return Seal(hip=1.9*sin(t),rise=8+.5*sin(2*t),
                cx=41.8+.4*sin(t),cy=46.8+.52*sin(2*t),
                roll=1+2.1*sin(t),yaw=.16+.09*sin(t),press=-.22,
                tail=-1.2+2.8*sin(t-.28),spread=3.3*cos(t),
                curl=-2-3.2*sin(t),loose=1,
                gaze=.43*sin(t),look=.32+.25*sin(t),
                lid=curve(f,0,0,39,0,44,1,50,0),pout=.43,brow=.43)


def _blend(start,end,u):
    return Seal(**{k.name:mix(getattr(start,k.name),getattr(end,k.name),u) for k in fields(Seal)})


def _land(f):
    if f==0:
        return _carry(0)
    c=lambda *k:curve(f,*k)
    a=_blend(_carry(0),Seal(),ease(f/16))
    a.rise=8*(1-sat(f/8)**2)
    a.loose=1-ease((f-2)/6)
    a.cy=c(0,46.8,5,49,11,61.8,19,48.3,26,52.6,35,51.4)
    a.press=c(0,-.22,7,-.18,11,.98,18,-.12,26,.07,35,0)
    a.roll=c(0,1,10,4,20,-7,28,-3,35,-4)
    a.lid=c(0,0,6,0,10,1,13,1,20,0)
    a.smile=c(0,0,9,.82,20,.42,35,0)
    a.tail=c(0,_carry(0).tail,9,5,14,-3,21,6,30,-1,35,0)
    a.curl=c(0,-2,7,8,14,-13,23,6,35,0)
    return a


def _sleep(f):
    t=2*pi*f/180
    inhale=.5-.5*cos(t-.12*sin(t))
    a=Seal(hip=-.9,cx=42.1,cy=69.8-1.05*inhale,
           roll=4+.69*sin(t),yaw=.21,press=.8-.08*inhale,
           tail=-1+1.4*sin(t),spread=-3,curl=-7+2.8*inhale,
           twitch=curve(f,0,0,99,0,103,-1.2,112,.75,122,0),
           lid=1,puff=.33,pout=.09,bubble=3.35+3.06*inhale)
    _sleep_bubble(a)
    return a


def _sleep_bubble(a):
    x,y=_nose(a)
    a.sx=x+.45*a.bubble
    a.sy=y-.8*a.bubble


def _doze(f):
    if f==47:
        return _sleep(0)
    c=lambda *k:curve(f,*k)
    a=_blend(Seal(),_sleep(0),ease(f/47))
    a.cy=c(0,51.4,15,59,23,55.4,37,71.5,43,69,47,69.8)
    a.lid=c(0,0,14,.89,22,.46,33,1)
    a.mouth=c(0,0,18,.7,23,1,29,.42,36,0)
    a.roll=c(0,-4,14,-7,29,2,37,6,47,4)
    a.curl=c(0,0,16,-6,25,4,39,-12,47,-7)
    a.bubble=c(0,0,33,0,47,3.35)
    _sleep_bubble(a)
    return a


def _wake(f):
    if f==0:
        return _sleep(0)
    c=lambda *k:curve(f,*k)
    a=_blend(_sleep(0),Seal(),ease(f/37))
    a.bubble=c(0,3.35,7,5.44,12,0)
    a.cy=c(0,69.8,6,70.5,18,45.8,25,48,33,54.5,41,50.7,47,51.4)
    a.roll=c(0,4,9,8,19,-13,31,2,47,-4)
    a.yaw=c(0,.21,20,.46,31,.35,47,.47)
    a.up=c(0,0,16,.53,24,.46,36,0)
    a.lid=c(0,1,6,1,12,.17,18,.99,26,1,37,0)
    a.smile=c(0,0,18,.87,32,.78,47,0)
    a.mouth=c(0,0,8,.1,20,1,23,.94,32,0)
    a.curl=c(0,-7,12,8,23,-12,33,8,47,0)
    a.tail=c(0,-1,6,-1,12,6,19,1,27,7,40,-1,47,0)
    _sleep_bubble(a)
    return a


_actions=dict(idle=_idle,look=_look,tap=_tap,trick=_trick,carry=_carry,
              land=_land,doze=_doze,sleep=_sleep,wake=_wake)


def pose(action,n):
    return _render(_actions[action](n))


def _lift(action,n,k):
    start=_actions[action](n)
    end=_carry(0)
    if k==0:
        return start
    if k==11:
        return end
    a=_blend(start,end,ease(k/11))
    # First the crest rises, then the hanging hindquarters catch up.
    a.cy=mix(start.cy,end.cy,ease(k/10))-.9*sin(pi*k/11)
    a.hip=mix(start.hip,end.hip,ease((k-1)/10))
    a.tail=mix(start.tail,end.tail,ease((k-1)/10))+3.4*sin(pi*k/11)
    a.curl-=6*sin(pi*k/11)
    # A released prop rises and contracts where the gesture was interrupted.
    # Never interpolate its centre towards an arbitrary bitmap origin.
    a.sx=start.sx+1.6*ease(k/7)
    a.sy=start.sy-min(3,max(0,start.sy-17))*ease(k/7)
    a.bubble=start.bubble*(1-ease(k/6))
    a.star=start.star*(1-ease(k/8))
    a.spin=start.spin+26*ease(k/8)
    a.love=start.love*(1-ease(k/7))
    a.spark=start.spark*(1-ease(k/6))
    a.pop=start.pop+.12*ease(k/6)
    return a


def lift(action,n,k):
    return _render(_lift(action,n,k))
