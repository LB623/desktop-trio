"""Naitang, a lop with a loose strawberry clasp. 60 Hz, desktop points, Y down."""
from dataclasses import dataclass, fields
from math import cos, sin, radians, pi
import ink as p
from performance import curve, ease, mix

ID = 'bunny'
NAME = '奶糖'
TRICK = '草莓跳跳糖'

PLUM = '2a1936'
COCOA = '743947'
MILK = 'fff9e9'
CREAM = 'ffe4b7'
SHADE = 'eba87e'


@dataclass
class Rig:
    x: float = 40
    y: float = 48
    roll: float = -2
    yaw: float = 0
    squash: float = 0
    breath: float = 0
    left: float = 0       # height of the ear tips relative to their roots
    right: float = 0
    swing: float = 0
    gaze: float = .28
    look: float = 0
    blink: float = 0
    smile: float = 0
    gasp: float = 0
    sniff: float = 0
    hip: float = 40
    air: float = 0
    tuck: float = 0
    lx: float = 33.8
    ly: float = 90.4
    rx: float = 47.3
    ry: float = 90.4
    palms: float = 0
    tail: float = 0


def _head(s,u,v):
    a=radians(s.roll)
    u*=1+.05*s.squash
    v*=1-.08*s.squash
    return s.x+u*cos(a)-v*sin(a),s.y+v*cos(a)+u*sin(a)


def _root(s,d):
    return _head(s,16.8*d,-15.35)


def _ear(s,d):
    # The top stays attached through the roll. Only the soft lower third
    # follows the previous acceleration and rolls inward against the floor.
    x,y=_root(s,d)
    lift=s.left-4.95 if d<0 else s.right-.37
    lift=max(lift,y+41.8-94)
    drift=s.swing*d+lift*.123
    space=(x if d<0 else 80-x)-20.5
    drift=min(space,drift)
    def knot(u,v):
        t=ease((v-1)/37)
        return u+t*drift,v-t*lift
    def bend(*coords):
        return tuple(n for u,v in zip(coords[::2],coords[1::2]) for n in knot(u,v))
    p.move(x,y,0,d,1)
    p.poly('bd7059',-4,0,(2,-13,12,-12,14,4),
           bend(15,12,20,28,16,36),bend(13,43,4,42,2,36),
           bend(-1,29,4,20,3,14),(2,9,-5,9,-4,0),sw=2,edge=PLUM)
    p.poly('ffbf7d',-2,-1,(2,-11,11,-9,12,2),
           bend(14,9,19,24,16,31),bend(11,27,9,35,3,30),
           bend(3,22,6,16,2,8))
    p.poly('ffe2a4',-2,0,(4,-11,11,-6,11,3),bend(9,10,8,15,5,15),(0,8))
    p.poly('ef806e',5,6,bend(12,10,16,27,12,34),bend(9,38,4,36,4,31),
           bend(3,23,8,19,5,6),sw=1.12,edge=COCOA)
    p.poly('ffc6b2',*knot(7,12),bend(11,18,14,31,9,34),bend(3,35,8,24,7,12))
    p.line('fff3c2',1.46,4,-6,(9,-5,10,0))
    p.line('f79668',1.47,*knot(14,30),bend(15,33,13,35))
    p.end()


def _pin(s,d=-1):
    x,y=_root(s,d)
    lift=s.left if d<0 else s.right
    return x-.27*d,y-2-.21*lift,s.roll+d*(24+1.34*lift)


def _berry(x,y,roll):
    p.move(x,y,roll)
    p.poly('b52652',-5,-3,(-9,1,-3,8,0,8),(3,8,9,1,5,-3),(3,-6,-2,-7,-5,-3),
           sw=1.68,edge=PLUM)
    p.poly('ff4858',-5,-2,(-6,2,-3,6,-1,6),(2,6,6,1,4,-3),(2,-5,-3,-5,-5,-2))
    p.oval('ff9a82',-3,-.4,1.76,1.6)
    for u,v in ((-3,-.6),(1,.2),(-1,3.3),(3.46,2.38)):
        p.oval('fff9b5',u,v,.77,.95)
    p.poly('23936b',-6.8,-6.2,(-3.9,-7.2,-2,-5.9),(-2.5,-8.19,1.18,-9.05),
           (2.09,-8.06,2.4,-6.2),(5.09,-7.68,7,-4.55),(3.15,-4.12,1,-1.96),
           (-1,-4,-4,-2.3),(-3.63,-4.1),sw=1.22,edge=PLUM)
    p.line('baf66c',1.65,-3.26,-5.23,(-.36,-5.64),(.19,-7.12))
    p.box('6deb98',2.06,-5.95,2,1.44)
    p.end()


def _eye(s,d):
    x=3.2+10.2*d+3.17*s.yaw
    p.move(x,-.6+1.6*s.look,0,(1 if d<0 else .86)-.12*d*s.yaw,1)
    # Soft eyelids close over the highlights. A sleeping eye curves the
    # opposite way to a happy squeeze.
    opened=1-s.blink
    if opened>.16:
        p.move(0,1.05*s.blink,0,1,opened)
        p.oval('fff3ca',0,0,5.54,6.2,1.37,PLUM)
        p.move(1.31*s.gaze,1.03*s.look)
        p.oval(PLUM,0,0,4.64,5.78)
        p.poly('ac5338',-3.8,1.1,(-2.9,4.95,2.4,5.54,3.81,1.4),(2,3,-1,4.5,-3.8,1.1))
        p.oval('ffca69',.14,3.9,1.66,.77)
        p.oval('fffefe',-1.56,-2.35,1.82,1.83)
        p.box('fff1be',1.61,.24,1.61,1.55)
        p.end()
        p.end()
    if s.blink>.63:
        arch=(3.7-7.6*s.smile)*ease((s.blink-.71)/.27)
        p.line(PLUM,1.85*ease((s.blink-.63)/.21),-4.59,.6,(-2,arch+.6,2,arch+.6,4.59,.6))
    p.end()


def _face(s):
    p.move(s.x,s.y,s.roll,1+.05*s.squash,1-.08*s.squash)
    # A cream curl at the crown and two fluffy cheek tufts.
    p.poly(SHADE,-23,-3,(-22,-15,-13,-21,-6,-21),
           (-10,-24,-6,-27,-1,-24),(0,-28,8,-27,7,-22),
           (19,-21,24,-13,24,-3),(30,5,25,10,24,10),
           (26,11),(20,20,9,21,0,20),(-11,21,-22,17,-26,11),
           (-24,10),(-29,9,-29,3,-23,-3),sw=2.12,edge=PLUM)
    p.poly(CREAM,-22,-3,(-20,-18,-8,-21,0,-20),
           (16,-23,24,-12,23,-3),(29,5,24,9,22,10),(24,11),
           (15,21,-13,21,-21,11),(-19,9),(-27,9,-27,3,-22,-3))
    p.poly(MILK,-19,-6,(-16,-17,-9,-19,-4,-20),(-8,-24,-7,-25,-1,-22),
           (1,-26,6,-26,5,-21),(12,-21,23,-14,21,-3),
           (27,0,25,7,22,8),(20,14,13,16,6,16),(-8,18,-18,12,-18,8),
           (-23,7,-24,2,-19,-6))
    # A broken caramel marking arcs above the far eye.
    p.poly('f0a35e',7,-20,(15,-20,21,-14,22,-7),
           (19,-12,16,-9,14,-10),(13,-14,10,-11,9,-15),(10,-17,8,-19,7,-20))
    p.line('ffca82',1.5,12,-18,(15,-17,17,-15))
    p.poly('ffdca0',-6,-18,(-3,-18,2,-22,4,-19),
           (1,-19,2,-15,-4,-13),(-2,-16,-2,-17,-6,-18))
    for d in (-1,1):
        p.move(3+d*14.08+2.8*s.yaw,6+1.3*s.look,0,d,1)
        p.oval('ffa497',0,0,4.79,2.57)
        for j in (-1,1):
            p.line('ef6c68',1.06,1.42*j+.45,-1.5,(1.42*j-.2,.06))
        p.end()
        _eye(s,d)
    p.move(3.95+5*s.yaw,5.03+2.55*s.look-.86*s.sniff)
    for d in (-1,1):
        p.move(0,0,0,d,1)
        p.oval('fffdf0',3.45,1.6,4.61,3.18)
        for j in (-1,1):
            whisk=2.1*j+.82*s.sniff+.53*s.breath
            p.line(COCOA,.98,8.72,3.55+j,(14.3,3.58+j+whisk*.35,20.7-2*s.yaw*d,3.82+j+whisk))
        p.end()
    if s.gasp>.02:
        p.move(0,3.18,0,.47+.5*s.gasp,s.gasp)
        p.oval('793044',0,2.4,3.87,3.33,1.09,PLUM)
        p.oval('ff7970',0,3.78,2.65,1.48)
        p.end()
    p.box('ffffff',-2.01,2.74,4.07,3.41,.67,1.05,COCOA)
    p.line('b17b75',.68,0,4.5,(0,6.12))
    p.line(PLUM,1.34,-5.16,2.01-s.smile,(-4,4.7,-1.6,4.28,0,1.65),
           (1.6,4.28,4,4.7,5.16,2.01-s.smile))
    p.poly('f67d78',-2.45,-.91,(-1.75,-2.06,2.51,-1.63,2.46,-.61),
           (1.54,.84,0,1.79),(-1.34,.93,-2.45,-.91),sw=1.12,edge=COCOA)
    p.box('ffdec8',-1.33,-1.05,1.71,.77)
    p.end()
    p.end()

def _tail(s,base):
    p.move(s.hip-25.1,base-12-max(-1.56,1.3*s.breath+2.2*s.tail),-8+12*s.tail)
    p.poly(CREAM,5,-5,(3,-12,-3,-10,-4,-7),(-9,-8,-11,-2,-8,1),
           (-11,5,-5,9,-3,7),(0,12,5,9,6,5),(12,2,8,-6,5,-5),sw=1.81,edge=PLUM)
    p.poly(MILK,4,-4,(2,-9,-3,-10,-3,-5),(-7,-7,-9,-2,-5,1),
           (-8,4,-3,6,-2,2),(1,7,4,3,4,-4))
    p.end()


def _foot(s,d,base):
    x=s.hip+d*(19.65-1.37*s.tuck)
    p.move(x,base-2.1,0,d*(1.04-.19*s.tuck),1.09+.51*s.tuck)
    p.poly(SHADE,-7.2,-1,(-10,-8,-6,-11,1,-10),(8,-11,13,-2,7,-.57),
           (4,.1,-4,.08,-7.2,-1),sw=1.78,edge=PLUM)
    p.poly(MILK,-5,-3,(-9,-8,-1,-11,4,-8),(8,-7,10,-2,6,-2),(1,-1,-4,-1,-5,-3))
    if s.tuck>.015:
        p.oval('ff9c8d',.93,-4.26,3.76*s.tuck,1.98*s.tuck)
        for j in (-1,0,1):
            p.oval('ee7775',.67+j*3.28,-7+.65*abs(j),1.05*s.tuck,.86*s.tuck)
    if s.tuck<.97:
        for j in (2.37,5.44):
            p.line('bb7163',1.1*(1-s.tuck),j,-1.7,(j+.5,-3.75))
    p.end()


def _body(s):
    base=95-s.air
    _tail(s,base)
    thick=1+.031*s.breath+.04*s.squash
    p.move(s.hip,base,0,thick,1)
    neck=min(-17,s.y-base+9)
    p.poly('d48155',-18,-8,(-22,-22,-16,neck,-4,neck),
           (11,neck,22,-22,19,-6),(15,0,-13,2,-18,-8),sw=1.94,edge=PLUM)
    p.poly(CREAM,-16,-9,(-19,-19,-13,neck,-3,neck),
           (9,neck,18,-24,17,-10),(15,-2,-10,-1,-16,-9))
    p.poly(MILK,-10,-12,(-11,-26,-6,neck+8,2,neck+7),
           (11,neck+6,16,-14,11,-9),(7,-4,-8,-5,-10,-12))
    for d in (-1,1):
        p.move(0,0,0,d,1)
        p.poly('d37e49',13,-7,(10,-17,14,-26,21,-22),(28,-20,28,-6,22,-4),
               (20,-1,14,-5,13,-7),sw=1.65,edge=PLUM)
        p.poly('f7a662',14,-9,(11,-19,19,-25,23,-19),(27,-14,21,-10,14,-9))
        p.line('ffd28b',1.45,18,-20,(21,-21,22,-18))
        p.end()
    p.end()
    for d in (-1,1):
        _foot(s,d,base)
    for d,x,y in ((-1,s.lx,s.ly),(1,s.rx,s.ry)):
        u=mix(s.x,s.hip,.33)+d*(11.54+1.03*s.breath)
        v=min(base-12,s.y+15.5)
        elbow=(u+d*(4.44+.6*s.breath),(v+y)*.5+3.71)
        p.line(PLUM,12.17,u,v,(*elbow,x,y-2.6))
        p.line(SHADE,9.58,u,v,(*elbow,x,y-2.6))
        p.line(CREAM,8.18,u+.7,v,(elbow[0]+.8,elbow[1],x+.7,y-2.12))
        p.line(MILK,5.25,u+.55,v+3.5,(elbow[0]+1.46,elbow[1]+1.34,x+.24,y-1.38))
    p.move(.36*s.x+.64*s.hip,min(base-10,s.y+18.8),0,thick,1+.055*s.breath)
    p.poly('a65446',-11,-2,(10,-3),(8,5),(5,5),(6,7),(1,9,-3,9,-6,6),
           (-5,5),(-8,5),(-8,2))
    p.poly('ffd78f',-12,-3,(10,-4),(8,4),(4,3),(5,6),(2,6,1,7,0,8),
           (-3,5,-5,5),(-4,3),(-7,4))
    p.poly(MILK,-9,-4,(8,-5),(5,2),(3,1),(2,4),(1,3),(-1,5),(-4,2),(-6,2))
    p.end()


def _paw(x,y,d,palms):
    p.move(x,y,d*palms*17,d,1)
    p.poly(SHADE,-5.92,-2.26,(-5.28,-9.7,4.65,-9.03,6.07,-2),
           (7.44,1.63,4.12,4.19,2.75,3.05),(1.88,4.06,-1.87,4.06,-2.94,3.25),
           (-6.67,3.78,-7.56,.34,-5.92,-2.26),sw=1.7,edge=PLUM)
    p.poly(MILK,-5.2,-1.63,(-4.65,-7.88,3.91,-7.54,5.26,-2),
           (5,2.56,-4.43,3.39,-5.2,-1.63))
    for j in (-1,1):
        p.line(COCOA,1.09,j*2.5,2.91,(j*2.12,.92))
    if palms>.03:
        p.oval('ffa48f',0,-1.62,2.54*palms,1.97*palms)
        for j in (-1,0,1):
            p.oval('ff857d',3.6*j,.92-.79*abs(j),.89*palms,.99*palms)
    p.end()


def _wrist(s,d,x,y):
    # Roll the short lower forearm in front of the cheek as it rises.
    reach=ease((81-y)/12)*ease((s.y+24-y)/8)
    if reach<=0:return
    u=mix(x,s.x+10.71*d,reach)
    v=y+reach*min(10.17,s.y+24-y)
    p.line(PLUM,10.85,x,y,(u,v))
    p.line(CREAM,7.82,x,y,(u,v))
    p.line(MILK,4.35,x+.9,y,(u+.62,v))


def _paint(s,berry=None,fx=None):
    _body(s)
    _ear(s,1)
    _face(s)
    _ear(s,-1)
    _wrist(s,-1,s.lx,s.ly)
    _wrist(s,1,s.rx,s.ry)
    _berry(*(berry or _pin(s)))
    for d,x,y in ((-1,s.lx,s.ly),(1,s.rx,s.ry)):
        _paw(x,y,d,s.palms*ease((90.4-y)/11))
    if fx: _sweets(*fx)


def _image(s,berry=None,fx=None):
    return p.render(80,0,lambda:_paint(s,berry,fx))


def _blend(a,b,t):
    if t<=0: return a
    if t>=1: return b
    return Rig(*(mix(getattr(a,f.name),getattr(b,f.name),t) for f in fields(Rig)))


def _idle(i):
    # The front toes take the weight. Only the chest, tail and soft tissue breathe.
    def c(*v):return curve(i,*v)
    a=2*pi*i/180
    s=Rig()
    s.breath=.78*sin(a)+.16*sin(2*a)
    s.y-=.74*s.breath
    s.roll+=.62*sin(a)
    s.sniff=.26*sin(2*a)+c(16,0,21,.9,27,0,31,.79,37,0,126,0,132,.84,139,0)
    s.gaze+=c(28,0,42,.44,61,.3,95,0,146,0,162,-.47,177,0)
    s.look=c(28,0,50,-.27,66,.05,88,0)
    s.blink=c(87,0,91,1,93,1,100,0)
    s.left=.55*sin(a)+c(31,0,40,5.8,48,-1.9,55,.84,66,0)
    s.right=-.45*sin(a)+c(38,0,47,2,59,0,136,0,145,3.81,153,-.95,164,0)
    s.swing=.6*sin(a)+c(29,0,39,-.83,51,1.05,68,0)
    s.tail=c(46,0,54,1.37,62,-.23,70,.67,78,0)
    return s


def _look(i):
    def c(*v):return curve(i,*v)
    s=Rig()
    s.gaze+=c(0,0,5,.86,13,.59,40,.75,48,-.24,63,0)
    s.look=c(0,0,8,-.39,19,-.54,32,-.38,41,.27,54,0)
    s.yaw=c(4,0,18,.92,28,.77,41,.86,61,0)
    s.x+=1.62*s.yaw
    s.y+=c(4,0,9,1.27,20,-3,28,-1.57,44,-1.91,57,1.18,66,0)
    s.roll+=c(4,0,19,4.76,25,3.81,42,4.61,59,-.88,68,0)
    s.blink=c(45,0,48,1,50,1,56,0)
    s.sniff=c(20,0,24,1,28,0,32,.89,39,0)
    s.breath=c(4,0,20,1,51,.2,70,0)
    s.left=c(8,0,17,-2.15,27,6.34,33,2,48,4.31,62,-.84,70,0)
    s.right=c(6,0,14,4,24,-1.7,34,3.35,46,1,58,2.6,67,0)
    s.swing=c(6,0,16,-2,27,.68,45,0,57,2.3,63,-.88,71,0)
    lift=c(10,0,21,1,31,.81,50,0)
    s.ry-=4.33*lift
    s.rx+=1.62*lift
    s.tail=lift
    return s


def _tap(i):
    def c(*v):return curve(i,*v)
    s=Rig()
    # Sink against the tap, rub the cheek with the near paw, then uncurl.
    s.squash=c(0,0,6,.94,13,-.53,21,.29,31,.1,47,0)
    s.y+=c(0,0,6,4.83,14,-3.59,22,1.02,32,-.4,43,1,55,0)
    s.x+=c(1,0,19,-1,34,-.9,48,0)
    s.roll+=c(0,0,6,1.34,18,-4.87,25,-3.25,32,-5.17,45,.99,56,0)
    s.blink=c(0,0,4,1,10,1,16,.05,23,1,33,1,40,0)
    s.smile=c(0,0,5,1,34,1,53,0)
    s.gasp=c(8,0,17,.8,26,.14,39,0)
    s.sniff=c(4,0,14,1,20,0,32,.91,40,0)
    s.left=c(0,0,5,5,15,-3.3,21,9.4,27,-1.64,34,5.64,42,-1.7,53,0)
    s.right=c(0,0,8,4.7,17,-3.7,24,6,30,1,42,3.71,51,-.82,59,0)
    s.swing=c(5,0,13,2.6,24,-1.82,31,1.47,40,-1.22,49,.46,59,0)
    rub=c(6,0,13,.19,21,1,27,.84,33,1,39,.52,48,0)
    s.lx=mix(s.lx,s.x-9.8,rub)
    s.ly=mix(s.ly,s.y+12.16,rub)
    s.palms=.39*rub
    s.tail=1.56*rub
    return s


def _carry(i):
    a=2*pi*i/72
    s=Rig()
    s.x+=.36*sin(a)
    s.y=34.88+.56*sin(2*a)
    s.roll+=2.19*sin(a)
    s.gaze+=.4*sin(a)
    s.look=.8
    s.gasp=.55+.17*sin(a)
    s.blink=curve(i,39,0,43,1,45,1,52,0)
    s.breath=.51*sin(2*a)
    s.hip+=2.07*sin(a)
    s.air=9.5+.95*sin(2*a)
    s.tuck=s.palms=1
    s.lx,s.ly=31.2+2.54*sin(a-.53),68+1.35*sin(a+.8)
    s.rx,s.ry=49.8+2.41*sin(a-.71),68.75-1.8*sin(a+.8)
    s.left=-.54+1.64*sin(2*a-.65)
    s.right=1.17*sin(2*a-.18)
    s.swing=1.85*sin(a-.81)
    s.tail=sin(a+.81)
    return s


def _land(i):
    def c(*v):return curve(i,*v)
    entry=_carry(0)
    s=_blend(entry,Rig(),min(1,(i/9)**2))
    # The forepaws touch two frames before the haunches. The ears follow
    # the falling head before folding out with the recoil.
    s.air=entry.air*max(0,1-(i/11)**2)
    s.squash+=c(7,0,13,1.15,19,-.24,27,.08,35,0)
    s.y+=c(7,0,13,6.1,20,-1.75,26,.62,35,0)
    s.blink=c(6,0,10,1,16,1,22,0)
    s.smile=c(6,0,11,1,24,.6,35,0)
    s.left+=c(0,0,9,8.11,16,-2.81,22,3.78,27,-.97,35,0)
    s.right+=c(2,0,10,6.47,17,-3.14,24,3.65,31,-.52,35,0)
    s.tail+=c(5,0,12,1.7,20,-.97,32,0)
    return s


def _sleep(i):
    a=2*pi*i/180
    s=Rig(x=39.43,y=70.4,roll=4.19,squash=.91,blink=1)
    s.breath=.94*sin(a)
    s.y-=.73*s.breath
    s.roll+=.55*sin(a)
    s.sniff=.56*sin(a)+curve(i,105,0,111,.87,117,0)
    s.swing=.44*sin(a)
    s.tail=.41*sin(a)+curve(i,138,0,146,.78,155,0)
    return s


def _rest(i,waking):
    def c(*v):return curve(i,*v)
    if waking:
        s=_blend(_sleep(0),Rig(),ease((i-3)/25))
        s.y+=c(0,0,5,1.05,27,-3.25,34,1.23,44,0)
        s.blink=c(0,1,8,.41,14,1,18,1,26,0,31,.59,39,0)
        s.roll+=c(1,0,12,2,23,-4.12,31,1.61,41,0)
        s.left=c(6,0,24,-5.7,32,6.6,38,-2.5,47,0)
        s.right=c(7,0,27,-4.21,34,7.15,41,-1.2,47,0)
        s.sniff=c(17,0,23,1,28,.05,34,.74,42,0)
        s.tail=c(8,0,20,1.27,32,-.34,43,0)
    else:
        s=_blend(Rig(),_sleep(0),ease((i-15)/26))
        s.y+=c(0,0,9,1.15,17,-3.49,26,2,34,0,40,.8,47,0)
        s.blink=c(0,0,9,.58,16,1,22,1,28,.44,36,1)
        s.gasp=c(6,0,17,1,22,.82,30,0)
        s.roll+=c(2,0,18,-3.81,30,2.39,41,0)
        s.left=c(2,0,21,-2.67,31,6,37,10,46,0)
        s.right=c(2,0,23,-1.68,35,9,46,0)
    return s


def _trick(i):
    # A double sniff, a left-ear flick, a bounce on the far ear and a
    # precarious catch. Smelling the fruit sets off the bigger second hop.
    def c(*v):return curve(i,*v)
    s=Rig()
    jump=max(0,1-((i-136)/12)**2)
    s.air=10.48*jump
    s.tuck=c(124,0,133,.89,140,.79,148,0)
    s.hip+=1.1*jump
    s.x+=c(0,0,12,-.84,21,.34,31,-1.5,45,.15,62,1.24,74,1.61,83,.91,101,1.27,
           114,.7,125,-.63,136,1.64,154,.2,168,-1.61,177,-.82,194,.8,212,0)
    s.y+=c(3,0,15,-1.28,24,.7,32,4.7,42,-4.43,50,.6,60,-1.35,67,-2.28,
           74,2.25,82,-1.25,93,1.62,99,-.7,105,1.76,114,-.68,123,5.39,
           131,-2.46,138,.07,144,1.83,150,5.11,157,-1.62,165,-.24,172,2.31,
           182,-1.14,196,.72,212,0)-s.air
    s.roll+=c(0,0,11,-3.61,21,.81,32,-5.97,42,6.14,51,1.35,65,.53,74,6.74,82,1.1,
              95,3,103,.35,117,-1.45,125,-3.31,134,5.3,144,2.4,150,-.81,
              163,1.8,172,-5.5,180,-2.18,189,-3.56,203,1.01,215,0)
    s.squash=c(22,0,32,.9,42,-.54,52,.28,65,0,73,.6,82,-.15,92,0,104,.27,111,-.1,
                123,1.11,130,-.71,139,-.24,150,1.07,158,-.41,170,.53,182,0)
    s.breath=c(0,0,13,.78,22,-.47,31,.59,44,-.35,56,.72,77,0,
               109,.39,119,1.56,132,-.62,144,0,157,1.18,174,-.35,186,.72,209,0)
    s.yaw=c(1,0,10,-.56,27,-.43,41,-.58,63,.78,84,.8,102,.31,121,-.12,132,.23,
            146,.14,166,-.53,181,-.24,203,0)
    s.gaze+=c(0,0,6,-1.44,30,-1.18,40,-1.42,62,.85,86,.9,101,.21,123,-.17,
              144,.36,161,-1.18,172,-1.4,191,-.74,205,0)
    s.look=c(1,0,8,-.79,38,-.67,59,-.87,69,-.6,83,-.17,101,.96,120,.59,135,-.8,
             160,-.89,170,-.54,189,.48,206,0)
    s.blink=c(19,0,22,.69,27,0,31,1,36,1,41,0,67,0,71,1,75,1,81,0,100,0,104,.72,
              109,0,119,.74,124,.56,128,1,137,1,142,0,145,0,149,1,151,1,
              155,0,166,0,170,1,187,1,195,0)
    s.smile=c(16,0,31,.81,46,0,61,.23,73,.94,85,0,106,.41,122,0,130,1,142,.2,
              152,.8,160,.36,170,1,195,1,215,0)
    s.gasp=c(11,0,18,.21,28,0,43,.9,61,.43,72,.07,80,.58,101,.14,109,0,121,.86,
             125,.18,130,1,138,.9,146,0,162,.63,172,.85,187,.46,201,0)
    s.sniff=c(0,0,7,1,12,-.23,16,1.12,23,.04,36,.91,44,.25,72,0,99,.31,109,1.17,
              112,-.43,116,1.29,121,0,125,1.26,131,-1,143,.38,160,0,181,.96,204,0)
    # Opposing beats travel down each ear at different speeds.
    s.left=c(0,0,10,4.8,16,-2.44,23,6.74,33,-1.21,39,11.43,48,-4.36,56,6.9,64,-1.75,
             74,4.6,88,-1.41,99,1.62,105,4.35,113,0,121,5.25,130,-5.83,141,11.4,
             149,6.43,155,-4.13,163,6.2,172,8.96,181,-1.53,191,4.75,201,-1.16,214,0)
    s.right=c(6,0,17,2.54,25,-1.24,34,4.7,43,-2.58,53,4,63,-2.81,73,8.27,
              78,-1.17,86,6.34,93,-2.35,112,1.68,123,6.85,132,-5.11,145,10.14,
              152,3.56,158,-3.46,167,5.44,180,-1.78,193,3.62,205,0)
    s.swing=c(0,0,17,2.31,30,-1.7,42,1.34,57,-1.64,78,.82,96,-1.43,119,1.74,
              131,-2.83,147,1.85,160,-1.51,168,2.95,178,-1.66,189,.92,211,0)
    s.tail=c(0,0,16,1,23,0,35,1.46,48,-.24,68,1,78,-.79,89,1.18,100,0,124,1.7,
             133,-.78,148,1.6,157,-.62,170,1.08,177,0,182,1.11,190,0,198,.86,208,0)

    # Lift the hands one at a time. Both palms then share a moving socket.
    catch=c(78,0,95,1,129,1,135,.48,142,0)
    cup=c(79,0,94,1,129,1,140,0)
    cx=c(78,49,103,49,111,45,121,45,130,43,136,45)
    cy=s.y+c(80,24,99,26,105,28,112,23.41,121,26.3,128,20.5,133,18,142,28)
    s.lx=mix(s.lx,cx-6.52,catch)-2.15*jump*ease((143-i)/7)
    s.ly=mix(s.ly,cy,catch)-jump*c(125,0,132,14,137,12,143,0)
    s.rx=mix(s.rx,cx+6.52,c(69,0,90,1,129,1,136,.43,144,0))+3.57*jump*ease((145-i)/9)
    s.ry=mix(s.ry,cy-.79,c(69,0,90,1,129,1,136,.43,144,0))-jump*c(126,0,131,14,139,10,145,0)
    s.palms=.61*cup+c(130,0,137,.71,143,0)
    nuzzle=c(168,0,180,1,189,.92,201,0)
    s.lx=mix(s.lx,s.x-9.7,nuzzle)
    s.ly=mix(s.ly,s.y+13.17,nuzzle)
    return s


def _cup(s):
    return (s.lx+s.rx)*.5,(s.ly+s.ry)*.5-7.27


def _arc(a,b,t,height):
    # Solve the two halves of a constant-gravity flight for the chosen apex.
    u=(a[1]-height)**.5+(b[1]-height)**.5
    return mix(a[0],b[0],t),mix(a[1],b[1],t)-u*u*t*(1-t)


def _clasp(s,i):
    if i<=39 or i>=167:
        return _pin(s)
    if i<69:
        a,b=_pin(_trick(39)),_pin(_trick(69),1)
        t=(i-39)/30
        x,y=_arc(a,b,t,12.59)
        return x,y,mix(a[2],b[2]+360,t)
    if i<=77:
        return _pin(s,1)
    if i<101:
        a,b=_pin(_trick(77),1),_cup(_trick(101))
        t=(i-77)/24
        x=mix(a[0],b[0],t)+13.42*sin(pi*t)
        return x,mix(a[1],b[1],t*t),mix(a[2],-18,t)
    if i<=128:
        return *_cup(s),curve(i,101,-18,107,13,114,-7,121,0,128,-17)
    t=(i-128)/39
    x,y=_arc(_cup(_trick(128)),_pin(_trick(167)),t,12.17)
    return x+7.42*sin(pi*t),y,mix(-17,_pin(_trick(167))[2]-360,t)


def _glint(x,y,scale):
    if scale<=.06:return
    p.move(x,y,0,scale,scale)
    p.poly('ffda5f',0,-5,(1,-1),(3.5,0),(1,1),(0,5),(-1,1),(-3.5,0),(-1,-1),
           sw=1.19,edge='873952')
    p.box('fffdf2',-1,-1.28,2,2.56)
    p.end()


def _sweets(i,gain):
    # A sneeze scatters three strawberry flowers. The petals have their
    # own arcs, independent of both the bunny and the flying clasp.
    for start,span,x,y,spin,size in ((126,43,7,18,124,.98),
                                     (129,34,72,12,-173,.83),
                                     (134,38,62,7,143,.72)):
        t=(i-start)/span
        if not 0<t<1:continue
        r=size*gain*ease(t/.23)*ease((1-t)/.35)
        if r<.06:continue
        u=mix(43,x,1-(1-t)**2.4)
        v=mix(49,y,1-(1-t)**2)+26*t**3
        p.move(u,v,spin*t,r,r)
        for _ in range(5):
            p.oval('ff92a2',0,-3,2.09,2.66,1.22,'7e274e')
            p.ctx.rotate(72)
        for _ in range(5):
            p.oval('fff8ed',0,-2.73,1.61,2)
            p.ctx.rotate(72)
        p.oval('ffe258',0,0,1.83,1.83,.85,'bd473d')
        p.end()
    _glint(12,18+.42*(i-137),gain*curve(i,130,0,137,.97,147,0))
    _glint(73,28-.42*(i-148),gain*curve(i,138,0,148,1.14,159,0))
    _glint(12,23-.34*(i-173),gain*curve(i,168,0,173,.99,187,0))


def _rig(action,i):
    if action in ('doze','wake'):
        return _rest(i,action=='wake')
    return {'idle':_idle,'look':_look,'tap':_tap,'trick':_trick,'carry':_carry,
            'land':_land,'sleep':_sleep}[action](i)


def pose(action,n):
    """One straight-alpha 160 by 204 frame. The ground line is at y=190."""
    s=_rig(action,n)
    if action=='trick':
        return _image(s,_clasp(s,n),(n,1))
    return _image(s)


SHADOW=(80,54,.2)


def shadow(action,n):
    if action=='carry':return 80,45,0
    if action not in ('land','trick'):return SHADOW
    s=_rig(action,n)
    fade=ease(n/9) if action=='land' else 1
    return 2*s.hip,54-1.39*s.air,(.2-.011*s.air)*fade


def lift(action,n,k):
    """Lift the head first. The haunches and ear tips follow with a delay."""
    if k<=0:return pose(action,n)
    if k>=11:return pose('carry',0)
    start,end=_rig(action,n),_carry(0)
    t=ease(k/10.53)
    lag=ease((k-1)/10)
    s=_blend(start,end,t)
    s.air=mix(start.air,end.air,lag)
    s.ly=mix(start.ly,end.ly,lag)
    s.ry=mix(start.ry,end.ry,lag)
    s.left-=(t-lag)*(start.y-end.y)*.87
    s.right-=(t-lag)*(start.y-end.y)*.63
    s.swing+=1.32*sin(pi*k/11)
    if action!='trick':return _image(s)

    # The loose clip curls back over the crown. Turn by the shorter arc
    # even if interrupted mid-spin. Flowers finish their separate flights.
    berry=None
    if 39<n<167:
        x,y,r=_clasp(start,n)
        u,v,a=_pin(s)
        f=ease(k/10)
        arc=sin(pi*f)
        # From the cheek, curl around the ear. From the far ear,
        # travel across the forehead. Close the eyes under the clip.
        cheek=ease((y-start.y+2)/17)*ease((61-x)/11)
        if 78<n<134:
            s.blink=max(s.blink,curve(k,0,0,3,.99,5,1,9,0))
        x=mix(x,u,f)-17.85*cheek*arc
        y=mix(y,v,f)-min(17,max(0,min(y,v)-11.6))*arc
        berry=x,y,r+((a-r+180)%360-180)*f
    return _image(s,berry,(n+k,1-lag) if n>126 else None)
