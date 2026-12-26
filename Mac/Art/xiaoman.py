"""Xiaoman's work clothes, amber spectacles and short braided bunches.

Use the same face and jacket from the two profiles through the frontal pose.
Both variants keep the standard hardhat contact surface and eye sockets.
"""
from math import cos, radians, sin
import ink as p
import turn, pickup, thumb, character
from performance import ease, mix

_rgba, _tint = p.rgba, turn._tint
_helmet, _cap, _pickup, _ready = p.helmet, turn._cap, pickup.draw, character.draw_ready

# Keep trouser cuffs and short sleeves continuous with the turn's depth tints.
_day = {
    'f19911':'71379a', 'ffc526':'b56cf2', 'ffe870':'ec9cff',
    'ffef99':'ffc7fa', 'ffe993':'ffd1ff', 'fffbe0':'fff9ed',
    'd77611':'532580', 'ffc328':'9e59df', 'fff195':'ffbefe',
    'd77713':'683688', 'e58a10':'8448a5', 'e88709':'733598',
    'ffbc1d':'c068ef', 'fff59e':'f7bdff', 'fffadd':'fff4fb',
    'd19869':'b96c50', 'f4d6aa':'ffc082', 'fff0ce':'ffdc93',
    'ffe4bc':'ffdbad', 'fff9dd':'fff2c0', 'deb58b':'df915c',
    'ffefcd':'fff0b1', '2f3668':'205e63', '37488a':'2b9284',
    '232549':'223349', '242d60':'19485a', '465da0':'4dc4a1', '364279':'247e77',
}
_night = {
    'f19911':'19888e', 'ffc526':'52d5bb', 'ffe870':'b3ffd5',
    'ffef99':'e1ffdc', 'ffe993':'c4ffef', 'fffbe0':'fffffe',
    'd77611':'164473', 'ffc328':'258cb2', 'fff195':'92f4ff',
    'd77713':'116278', 'e58a10':'168591', 'e88709':'224777',
    'ffbc1d':'329dc2', 'fff59e':'c6fffa', 'fffadd':'ffffff',
    'd19869':'35264c', 'f4d6aa':'683d7d', 'fff0ce':'864a9a',
    'ffe4bc':'975a98', 'fff9dd':'be7edd', 'deb58b':'348794',
    'ffefcd':'91f2e3', '2f3668':'3e315e', '37488a':'5e3d80',
    '232549':'251e41', '242d60':'37244e', '465da0':'905caa', '364279':'603a77',
}


def _badge(q,night):
    # A flower with a brass nut at its centre, or a four-point inspection lamp.
    # The pin stays on the forehead as the visor rotates independently.
    p.move(12.45*q,-14.9+.68*q,-8*q,1-.08*q,1)
    if night:
        p.box('2b3151',-10,-3.1,20,7.2,2,1.57)
        p.box('6493a6',-9.1,-2.56,18.2,1.48,.68)
        p.box('2c2547',-5.6,-5.6,11.2,11.2,2.1,1.4)
        p.poly('ffa738',0,-7.9,(2.48,-2.58),(7.56,0),(2.51,2.3),(0,7.24),
               (-2.5,2.3),(-7.56,0),(-2.48,-2.58),sw=1.32)
        p.poly('fff896',0,-5.54,(1.32,-1.49),(5.31,0),(1.23,1.13),(0,4.74),
               (-1.26,1.12),(-5.32,0),(-1.32,-1.48))
        p.box('fffff4',-1.83,-1.79,3.56,3.27)
    else:
        for outline in (True,False):
            for i in range(5):
                a=radians(72*i)
                x,y=sin(a)*4.36,-cos(a)*4.22
                p.oval('ffb32a',x,y,3.28,3.27,1.67 if outline else 0)
                if not outline:
                    p.oval('fff180',x,y-.62,2.88,2.5)
                    p.box('fffacf',x-.9,y-2.52,1.61,1.13)
        p.oval('bd6735',0,.2,3,3,1.25,'6d3435')
        p.oval('ff9533',.23,-.31,1.94,1.9)
        p.box('ffed98',-.92,-1.99,1.93,1.59)
    p.end()


def _braid(side,q,swing):
    # The far bunch tucks behind the cheek. Rotate each plait at the tie
    # so the two loose ends respond to the knees and the counter-swing.
    span=1 if side<0 else 1-ease(q/.91)
    if span<=0: return
    p.move(side*(22.7+.4*q)-8*(1-span),8+.94*q,side*12+swing,
           side*(.42+.58*span),.27+.73*span)
    p.path('43273d',[-1,-4,(8,-6,13,3,7,9),(14,15,7,21,2,20),
           (-3,22,-6,15,-4,11),(-9,5,-6,0,-1,-4)],1.83)
    p.poly('803c42',0,-2,(8,-4,11,4,5,8),(4,4,1,3,-2,2))
    p.poly('be6554',4,0,(9,1,9,4,6,5))
    p.poly('703448',1,7,(7,9,12,15,4,18),(5,14,1,13,-3,11))
    p.line('ad5650',1.73,4,10,(7,12,6,14))
    p.move(1,17,12+.42*side*swing)
    p.path('42253f',[-3,2,(-3,8,5,11,9,7),(6,6,5,4,4,1)],1.45)
    p.poly('8c424c',-.3,3.2,(4,4,3,7,6,7),(2,7.9,0,5,.2,4))
    p.box('e08142',-4,-2.1,9,5,1.84,1.3)
    p.box('ffda60',-3.46,-1.5,7.72,2.39,1)
    p.end()
    p.end()


def _lens(x,y,w,far,gaze,look,blink,brow,pupil,smile):
    p.move(x,y,0,w,1)
    # The metal frame stays round through a blink. The scene still draws
    # the two moving pupils for home and blink using the shared eye anchors.
    p.oval('432440',0,.25,9.35,8.53,1.27)
    p.oval('ffca78',0,.22,8.81,7.79)
    p.oval('ffd393',0,.33,7.94,6.86,.73)
    p.move(0,0,0,1,1-.94*blink)
    p.oval('ddf7f0',0,.15,7.66,6.41)
    p.oval('fff9df',.3,.39,6.99,5.33)
    if pupil:
        p.oval(p.INK,gaze,look,2.05,2.34)
        p.box('fffef5',gaze-.15,look-1.86,.9,.91)
    p.end()
    lid=ease((blink-.52)/.41)
    if lid:
        y=-.29+1.34*smile
        arch=1.87-4.19*smile
        p.line(p.INK,1.59*lid,-5.98,y,(-2.5,arch,3.5,arch,6.05,y))
    p.move(0,-4.62-1.16*brow,(-1 if far else 1)*(5-14*brow),-1 if far else 1,1)
    p.poly('392238',-7,.15,(-3,-3.75,3,-2.54,6,-.67),
           (5.24,.9),(-.2,-.82,-3,-1,-6.64,1.21))
    p.end()
    p.move(0,0,0,-1 if far else 1,1)
    p.line('fff7c5',1.28,-7.7,-3.57,(-6,-5.94,-4.9,-6.14))
    p.line('fffad7',1.26,6.2,5.24,(4.67,6.39,2.71,6.97))
    p.end()
    p.end()


def _mouth(q,brow,s):
    # The grin settles into a pursed lip while reaching for the handle.
    # Let it open from that same curve when startled or picked up.
    smile=max(0,s.get('smile',0))
    gasp=max(s.get('surprise',0),.94*s.get('alert',0))
    effort=s.get('mouth',0)
    focus=ease(max(s.get('reach',0),s.get('glance',0),-s.get('brow',0)))
    doze=s.get('doze',0)
    quiet=max(focus,doze)*(1-ease(smile))
    p.move(11.35*q,13.11+.4*brow,-4.63*q)
    w=6.65-2.63*quiet
    if effort>.01:
        w+=2.26*effort
        p.path('fff7df',[-w,1.22,(-3,-.85,3,-.85,w,1.22),
               (w,1.22+2.64*effort),(1,.1+2*effort,-1,.1+2*effort,-w,1.22+2.64*effort)],1.34)
        for dx in (-2,2):
            p.line('b5725e',.72*effort,dx,.63,(dx-.28,.63+1.86*effort))
    else:
        w=mix(w,3.94,gasp)
        tip=mix(-.57+1.79*quiet-doze,1.2,gasp)
        top=mix(1.46-1.95*quiet+2.15*doze,-4.44,gasp)
        base=mix(2.68+4.53*smile-2.19*quiet+2.15*doze,6.93,gasp)
        p.path('6c2635',[-w,tip,(-2.9-gasp,top,2.9+gasp,top,w,tip),
               (4.39,base,-4.39,base,-w,tip)],1.41)
        if smile>.19:
            p.line('ff846a',1.96*smile,-2.04,2.18+1.82*smile,(1.06,1.29+1.82*smile,2.3,1.9+1.82*smile))
        if gasp>.27:
            p.oval('ff8563',0,.98+2.05*gasp,2.32*gasp,1.16*gasp)
        tooth=(1-quiet)*(1-ease(2.5*gasp))
        if tooth:
            p.box('fff7dd',2.1*q-1.3,.26,2.6,(1.4+smile)*tooth,.52)
    p.end()


def _face(x,y,yaw,roll,drop,eye,look,blink,brow,s=None):
    side=1 if yaw>=0 else -1
    q=abs(yaw)
    c=turn._at(q)
    pose=s or {}
    t=pose.get('turn',0)
    p.move(x,y,roll,side,1)
    lean=pose.get('lean',0)
    sway=-.72*(side*roll+3*q)+5*pose.get('sway',0)-.43*lean
    # Her fist brushes the near braid aside while gripping the bib.
    sway+=pose.get('clutch',0)*(19+lean)+20*pose.get('brace',0)
    for d in (-1,1):
        _braid(d,q,sway)
    # Soft cheek, tapering chin and auburn bangs below the hardhat.
    p.path('dc7149',[*c((-23,1),(-23,5)),
           c((-25,-12,-17,-18,0,-18),(-26,-9,-14,-18,2,-18)),
           c((16,-18,25,-13,23,1),(17,-18,24,-10,25,-2)),
           c((26,11,21,19,12,22),(33,4,31,15,24,20)),
           c((7,25,-7,25,-12,22),(18,24,6,26,-4,23)),
           c((-21,19,-26,11,-23,1),(-15,22,-23,16,-23,5))],2.04)
    p.poly('ffb776',*c((-21,1),(-19,8)),
           c((-21,-16,21,-16,22,2),(-18,-13,17,-18,24,-1)),
           c((24,13,18,20,8,21),(32,4,29,14,23,19)),
           c((-9,25,-24,17,-21,1),(9,25,-17,20,-19,8)))
    p.poly('ffcc8b',*c((-18,7),(-8,9)),c((-9,4,9,4,18,7),(0,5,23,1,27,7)),
           c((19,14,10,20,0,21),(29,14,22,19,13,21)),
           c((-10,20,-19,14,-18,7),(5,21,-5,20,-8,9)))
    for d in (-1,1):
        v=1 if d<0 else 1-ease(q/.84)
        if v<=0: continue
        p.move(d*22.5+3*q,8.4+2*q,0,-d*v,v)
        p.poly('41243a',-4,6,(-10,-3,-6,-15,8,-21),(14,-15),
               (7,-10,10,-3,6,2),(3,-1),(1,5),sw=1.53)
        p.poly('9a4943',-3,-4,(-5,-8,3,-13,7,-13),(2,-9,6,-5,2,-1))
        p.oval('ffad6b',-1.63,.34,5.69,5.51,1.53)
        p.path('d46c44',[-4,1,(-4,-3,1,-3,1,1.64),(-2.51,2.53)])
        p.oval('ffda65',-2.83,4.26,1.77,1.77,.85)
        p.end()
    p.move(6.1*q,0)
    p.poly('583043',-20,-4,(-18,-15,0,-15,18,-14),
           (15,-8),(12,-3),(10,-8),(5,-4),(4,-9),
           (0,-5,-5,-2,-9,-1),(-7,-5),(-17,3),sw=1.25)
    p.poly('9c514d',-15,-5,(-10,-10,-5,-10,0,-10),(-7,-7),(-14,-2))
    p.end()
    p.move(1.25*t,.98)
    for d in (-1,1):
        u,v=c((-15*d,10.28),(-6 if d>0 else 23.51,10.43-1.57*(d<0)))
        p.oval('fa8863',u,v,4.98-.91*(d<0)*q,2.28)
        for j in (-1,0,1):
            p.box('ac4a3c',u+2.95*j-.7,v-.53+(.43 if j else -.85),1.35,1.28)
    p.line(p.INK,2.69,-22+4*q,2,(-11+3*q,1))
    if q<.53:
        p.line(p.INK,2.69*(1-ease(q/.53)),22+3*q,2,(11+8*q,1))
    p.line(p.INK,2.31,8.99*q-3.39,.37,(9.11*q,-1.11,9.23*q+3.4,.22))
    for f in (1,0):
        u,v=c((10.55 if f else -10.55,.2),(18.55,-.94) if f else (.25,.38))
        _lens(u,v,mix(.955,.8 if f else 1,q),f,side*eye,-.72+look*3.26,
              blink,brow*(1-.54*q*f),pose.get('pupil',True),ease(pose.get('smile',0)))
    p.oval('e8784e',10.05*q,5.06,2.99,2.25)
    p.oval('ff9b62',10.05*q,4.71,2.62,1.75)
    p.box('ffd69c',9.89*q-1.51,3.48,2.26,1.19,.52)
    _mouth(q,brow,pose)
    p.end()
    if s is None:
        turn._cap(p,q,drop)
    else:
        p.helmet(s)
    p.end()


def _jacket(x,y,roll,yaw,night,offset=0):
    p.move(x,y,roll)
    p.path('462556' if night else 'ba6546',[-20,-2,(-23,-15,-21,-27,-12,-29),
           (12,-29),(19,-28,23,-10,20,-2),(5,4,-9,5,-20,-2)],2.01)
    p.poly('844997' if night else 'ffda8e',-20,-9,(-23,-21,-17,-28,-12,-27),
           (12,-27),(20,-20,19,-14,19,-11))
    p.path('362743' if night else '17556a',[-21,-12+yaw,(-10,-11.5+2.5*yaw,10,-11.5-2.5*yaw,21,-12-yaw),
           (23,-6,20,1,16,3),(4,7,-12,6,-20,1)],1.72)
    p.move(3.56*yaw+offset,0,0,1-.045*yaw*yaw,1)
    if night:
        for d in (-1,1):
            p.move(0,0,0,d,1)
            p.poly('73438c',1,-21,(18,-22),(20,-6),(2,-4),sw=1.56)
            p.poly('a160b8',5,-20,(16,-21),(18,-11),(6,-8))
            p.poly('a2ffe3',1,-14,(19,-19),(19,-14),(1,-9))
            p.end()
        p.line(p.INK,2.25,-yaw,-21,(-yaw,-4))
        p.box('ffdf65',-2.5-yaw,-16,5,6.23,1.38,1.18)
        p.box('987371',-5,-6.19,10,7.39,1.6,1.5)
        p.box('373352',-3,-4.66,6,4.16,.6)
        p.line('ffdf9b',1.1,-3.9,-5.42,(3.9,-5.42))
    else:
        for d in (-1,1):
            p.move(0,0,0,d,1)
            p.poly('185264',7,-25,(14,-26),(15,-11),(9,-10),sw=1.46)
            p.line('50d5b0',2.9,11,-24,(12,-15))
            p.end()
        p.path('2ca091',[-15,-17,(14,-17),(17,-6,18,1,12,3),(-2,5,-14,5,-16,-1)],1.62)
        p.poly('54d4b0',-13,-15,(12,-16),(13,-6),(-13,-3))
        for d in (-1,1):
            p.oval('ffbd3e',d*11.4,-15.04,2.52,2.52,1.16)
            p.box('fff69f',d*11.4-1.32,-16.54,1.6,1.35)
        p.move(4*yaw,-10,14*yaw)
        p.box('ff7936',-2,-5,4.16,9,1.33,1.21)
        p.line('ffbd49',1.21,-.75,-3.36,(-.75,1.18))
        p.end()
        p.path('217b79',[-7.24,-10,(7.24,-10),(7.31,-2),(.3,1.27),(-7.24,-2)],1.46)
        p.line('77e6c8',1.21,-5.92,-8.43,(5.92,-8.43))
    p.end()
    p.end()


def install(skin):
    """Install one Xiaoman costume in the isolated drawing process."""
    night=skin=='night'
    colors={'classic':_day,'night':_night}[skin]
    p.rgba=lambda h:_rgba(colors.get(h,h))
    turn._tint=lambda a,b,t:_tint(colors.get(a,a),colors.get(b,b),t)

    def side_cap(s):
        _helmet(s)
        p.move(-1,-.48+s['helmet'],2.35+.6*s['turn'])
        _badge(1,night)
        p.end()

    def rotating_cap(ink,q,drop):
        _cap(ink,q,drop)
        p.move(-q,-.48+drop,2.35*q)
        _badge(q,night)
        p.end()

    def profile(head,s):
        if s.get('deferHead'): return
        gaze=4.25-1.03*s['look']+.64*s['alert']
        _face(*head,1,s['pitch'],s['helmet'],max(-4.46,min(4.46,gaze)),s['look'],s['blink'],s['brow'],s)

    def ready(ink,b,s):
        # The second sleeve pass in the fist tap would cover her entire braid.
        _ready(ink,b,dict(s,deferHead=True))
        profile(b['head'][0],s)

    p.helmet=side_cap
    turn._cap=rotating_cap
    p.face=profile
    turn._head=lambda ink,*args:_face(*args)
    p.body=lambda b,s:_jacket(*b['spine'][0],s['lean']*.81,1,night,3.7*s['turn']+1.25*s['sway'])
    turn._body=lambda ink,*args:_jacket(*args,night)
    # Avoid overpainting a second expression on the lenses or smile.
    pickup.draw=lambda ink,b,s:_pickup(ink,b,dict(s,gasp=0,surprise=s.get('gasp',0)))
    thumb._grin=lambda ink,b,s:None
    character.draw_ready=ready
    character.draw_nap=lambda ink,b,s:ink.draw_worker(b,dict(s,doze=ease((s['pitch']+3)/22)))
