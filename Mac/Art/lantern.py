"""A pocket light visits Dali's visor and finds its way back to Xiaoman.

One drawing process per outfit. All poses use the actor's right-facing
coordinates, in points at 60 Hz. The courier takes over on the release tick.
"""
from functools import lru_cache
from math import cos, hypot, pi, radians, sin
import sys

from archive import Bank, dump, res
import cards, firefly, forge, handoff, identities, pickup, receive, tap
import ink as p
from performance import curve, ease, ik, mix

ROOT = res/'Lantern'
# length, cue, x, y, branch, peak
SEND = (144, 78, 88, 31, 58, 78)
CATCH = (155, 34, 78, 11, 88, 114)
RETURN = (194, 132, 88, 34, 88, 132)
HOME = (160, 32, 78, 43, 31, 91)


def _arm(s,b,side,x,y,roll,active):
    root,rest=b[side+'Sleeve']
    wx,wy=b[side+'Hand'][0]
    # Turn the elbow down when the far hand opens. In the cupped pose
    # the elbow still points out, even as the palm crosses the chest.
    near=side=='near'
    a,d=(14.99,14.77) if near else (15.27,13)
    reach=hypot(x-root[0],y-root[1])-a-d
    stretch=.25*(reach+hypot(reach,1.8))
    bend=1 if near else 2*ease((x-root[0]-8)/15)-1
    u,v=ik(root,(x,y),a+stretch,d+stretch,bend)
    if not near:
        f=ease((23-(x-root[0]))/19)
        u=mix(u,root[0]+13.3,f)
        v=mix(v,root[1]+8.5+.33*(y-60),f)
    tap._arm(s,b,side,(u-rest[0])*active,(v-rest[1])*active,x-wx,y-wy,roll)


def _rig(i,clip,lean,dip,pitch,shrug,far,near,palm,cup):
    s,b=receive._base(lean,dip,pitch,shrug)
    active=ease(i/12)*ease((clip[0]-1-i)/12)
    x,y=far
    nx,ny=near
    _arm(s,b,'far',x,y,-26*palm,active)
    _arm(s,b,'near',mix(nx,x-16,cup),mix(ny,y+.75,cup),-43*cup,active)
    s.update(palm=palm,cup=cup,brace=.35*cup,smile=0,cross=0)
    return s,b


def _watch(s,b,x,y,f):
    # Rotate the actual target into the eye plane. The brows, blink and chin
    # can lag behind a glance without moving either pupil outside its lens.
    u,v=b['head'][0]
    a=radians(s['pitch'])
    dx=(x-u)*cos(a)+(y-v)*sin(a)-9.4
    dy=(y-v)*cos(a)-(x-u)*sin(a)-.7
    d=max(9,hypot(dx,dy))
    s['look']=f*(.72+2.62*dy/d)/3.26
    s['alert']=f*(4.13*dx/d-4.25+1.03*s['look'])/.64


def _outbound(i):
    # A soft knock in the bib. She parts her hands, looks across to Dali,
    # draws the light back and gives it a little push from below.
    c=lambda *v:curve(i,*v)
    lean=c(0,0,9,4,18,-3,28,6,36,2,45,-3,55,4,65,-9,71,-6,
           79,10,83,11,92,3,100,6,115,-2,127,1.7,143,0)
    dip=c(0,0,9,2.1,16,.24,22,3.7,30,.3,36,1.2,44,-.4,56,.8,
          66,4.6,74,.8,79,-.56,85,2.8,94,.25,103,1.6,114,.1,126,.8,143,0)
    pitch=c(0,-3,8,6,17,10,23,12,32,3,39,6,48,-7,54,-4,66,7,73,1,
            81,-10,93,-13,109,-6,119,-1,128,-5,143,-3)
    far=(c(0,67.4,11,61,20,52,28,55,43,72,55,76,66,63,72,70,
           78,82,82,83,97,75,107,73,122,64,134,69,143,67.4),
         c(0,76.16,9,69,19,68,23,71,31,67,42,59,54,61,66,69,72,61,
           78,46,82,44,92,56,99,60,109,56,122,74,129,77,143,76.16))
    near=(c(0,14.6,9,24,18,34,34,38,48,30,58,25,66,36,80,10,
            89,9,104,22,118,31,129,19,143,14.6),
          c(0,75.66,9,70,19,66,30,62,43,65,58,68,67,65,82,73,94,76,
            108,66,117,63,130,73,143,75.66))
    s,b=_rig(i,SEND,lean,dip,pitch,c(0,0,19,1.7,39,.2,67,2.4,83,.23,112,1,143,0),
             far,near,c(6,0,18,1,94,1,112,.5,125,0),c(8,0,19,1,29,1,43,0))
    s.update(blink=max(cards._arc(i,k) for k in (13,31,65,87,119)),
             brow=c(0,0,9,-.4,21,.9,28,1.3,40,.27,49,1.14,65,-.8,80,.9,103,.48,117,.8,143,0),
             helmet=c(0,0,10,.53,16,-.23,23,.88,31,-.41,38,0,67,1.15,74,-.49,85,1,94,-.41,105,.16,143,0),
             smile=c(0,0,18,.13,23,0,32,.91,46,.48,57,1,66,0,78,.8,101,1,118,.52,143,0),
             gasp=c(15,0,22,.65,30,0,66,0,74,.81,79,0))
    _watch(s,b,c(0,79,10,46,24,46,39,74,46,157,56,157,64,71,69,81,82,140,143,176),
           c(0,29,10,67,24,53,38,48,46,29,56,20,64,55,70,44,83,-28,100,-18,116,25,143,24),
           ease(i/6)*ease((143-i)/17))
    return s,b


def _perch(s,b):
    # The two tiny feet follow the outer bill through its independent
    # suspension and the head rotation, not the ceiling of the hardhat.
    a=radians(2.35+.6*s['turn'])
    x=27.5*cos(a)+12*sin(a)-1
    y=27.5*sin(a)-12*cos(a)-.48+s['helmet']
    u,v=receive._head(s,b,x,y)
    return u,v-7


def _arrival(i):
    c=lambda *v:curve(i,*v)
    lean=c(0,0,12,4,22,-4,32,2,40,7,47,-1,55,-4,63,3,69,8,76,2,82,4,89,8)
    dip=c(0,0,10,1.3,18,-.22,28,.64,34,.25,39,3.8,45,-.1,51,1.11,57,.17,
          66,2.61,72,.27,80,.8,84,.59,89,3.7)
    pitch=c(0,-3,11,-6,21,-12,34,-5,40,4.6,47,-7,54,-11,62,-5,68,5,76,-2,84,1,89,6)
    far=(c(0,67.4,13,69,25,65,34,67,40,72,53,66,61,71,71,80,80,81,85,80,89,78),
         c(0,76.16,16,73,29,77,37,73,44,68,53,71,63,65,72,54,78,57,84,55,89,61))
    near=(c(0,14.6,18,12,30,15,40,8,52,18,61,21,71,12,80,18,89,22),
          c(0,75.66,14,73,29,75,39,65,52,68,61,64,70,74,80,71,89,68))
    s,b=_rig(i,CATCH,lean,dip,pitch,c(0,0,20,.9,39,2.2,48,0,61,1,75,.2,89,1.3),
             far,near,c(51,0,61,.58,71,1),0)
    s.update(blink=max(cards._arc(i,k) for k in (12,37,59,87)),
             helmet=c(34,0,37,2.21,41,-.94,45,.53,49,-.28,55,0,61,.58,67,-.51,72,.28,82,0,89,.81),
             brow=c(0,0,10,.3,22,1.36,34,.57,39,-.89,47,1.32,55,.84,63,.14,71,1.1,84,.66,89,.32),
             gasp=c(26,0,36,.86,49,.34,57,0,65,.57,75,.2,84,0),
             smile=c(45,0,54,.63,61,.19,67,0,77,.61,84,.75,89,.5))
    x,y=_perch(s,b)
    _watch(s,b,c(0,138,21,118,32,82,40,x,60,x,71,87,79,84,89,79),
           c(0,15,21,-32,32,7,40,y,60,y,72,16,80,39,89,50),ease(i/8))
    return s,b


def _return(i):
    if i<=89:return _arrival(i)
    c=lambda *v:curve(i,*v)
    lean=c(89,8,96,2,104,4,114,-5,120,-9,125,-5,133,11.2,
           137,12,146,2.3,158,6,169,-2,180,1.6,193,0)
    dip=c(89,3.7,96,.24,103,1.36,112,.35,121,4.68,128,.46,133,-.31,
          139,3.21,149,0,157,1.7,165,.3,175,2.8,184,-.24,193,0)
    pitch=c(89,6,96,.4,104,3,112,-4,120,8,127,2,134,-9,148,-12,159,-6,
            167,-4,175,6,184,-6,193,-3)
    far=(c(89,78,96,75,104,76,111,70,121,61,126,67,132,82,136,84,146,79,
           156,74,165,72,176,65,185,69,193,67.4),
         c(89,61,96,55,104,58,113,62,121,69,126,63,132,48,136,45,
           146,54,156,62,166,67,177,77,185,74,193,76.16))
    near=(c(89,22,96,18,103,25,115,32,121,35,132,8,140,10,154,17,174,20,193,14.6),
          c(89,68,96,70,105,65,116,67,121,64,133,70,140,74,157,69,175,67,193,75.66))
    s,b=_rig(i,RETURN,lean,dip,pitch,c(89,1.3,97,.25,121,2.5,134,.92,143,0,175,1.1,193,0),
             far,near,c(89,1,144,1,157,.51,168,0),0)
    s.update(blink=max(cards._arc(i,k) for k in (87,110,124,141,174)),
             helmet=c(89,.81,94,-.47,99,.23,107,0,121,.8,129,-.77,140,1.04,146,-.48,154,0,176,.75,183,-.42,193,0),
             brow=c(89,.32,97,1.17,112,.45,121,-.72,135,.88,150,1.3,161,.32,174,.8,193,0),
             gasp=c(117,0,129,.72,134,0),smile=c(89,.5,99,.92,111,.67,120,0,132,0,141,.84,
                                                     158,.6,175,1,193,0))
    _watch(s,b,c(89,79,100,77,110,152,119,68,126,85,142,143,193,175),
           c(89,50,99,46,109,24,119,58,126,42,143,-24,163,16,193,23),ease((193-i)/11))
    return s,b


def _keep(i):
    if i<=89:return _arrival(i)
    # With nobody left to send it to, Dali shelters it in his bib.
    c=lambda *v:curve(i,*v)
    lean=c(89,8,96,2,105,-2,116,5,124,2,135,-2,143,1.34,154,0)
    dip=c(89,3.7,96,.24,104,.91,117,3.48,124,.51,132,1.8,143,-.33,154,0)
    pitch=c(89,6,96,.4,104,4,116,10,126,6,134,3,144,-6,154,-3)
    far=(c(89,78,96,75,103,68,116,52,123,53,132,62,142,70,154,67.4),
         c(89,61,96,55,104,62,114,70,120,72,128,68,142,77,154,76.16))
    near=(c(89,22,96,18,104,27,116,36,124,32,137,20,146,12,154,14.6),
          c(89,68,96,70,104,66,116,64,126,65,138,71,146,77,154,75.66))
    s,b=_rig(i,CATCH,lean,dip,pitch,c(89,1.3,97,.25,117,1.76,133,.24,154,0),
             far,near,c(89,1,118,1,131,0),c(100,0,113,1,120,1,130,0))
    s.update(blink=max(cards._arc(i,k) for k in (87,107,118,136)),
             helmet=c(89,.81,94,-.47,99,.23,106,0,118,.68,126,-.32,133,.42,145,0),
             brow=c(89,.32,97,1.17,106,.68,119,.29,133,1.1,154,0),
             smile=c(89,.5,99,.92,108,.66,121,.84,133,1,154,0))
    _watch(s,b,c(89,79,101,72,114,45,128,44,140,104),c(89,50,100,45,116,59,129,67,140,30),
           ease((154-i)/13))
    return s,b


def _welcome(i):
    c=lambda *v:curve(i,*v)
    lean=c(0,0,9,-2,17,4.2,26,9,32,7,38,12,47,3,56,5,66,-4,77,3,
           88,-3,98,-6,111,1,121,4,136,-1.9,148,1.1,159,0)
    dip=c(0,0,10,.91,19,-.31,26,.81,32,.15,38,4.3,45,.41,54,1.38,
          66,.16,77,2.84,86,1.03,96,2.1,108,.14,120,2.72,129,.41,140,1.1,159,0)
    pitch=c(0,-3,14,-11,25,-6,33,0,39,7,46,-1,55,3,66,7,78,12,
            88,8,99,11,110,2,120,8,131,-3,141,-6,149,-1,159,-3)
    far=(c(0,67.4,11,65,23,77,28,79,32,77,38,76,48,71,54,72,66,55,79,49,
           89,48,99,49,110,53,121,53,132,63,143,70,159,67.4),
         c(0,76.16,10,72,22,57,28,56,32,54,38,62,46,58,55,63,65,64,
           78,70,88,67,98,69,110,66,121,69,132,72,143,76,159,76.16))
    near=(c(0,14.6,11,19,20,26,32,34,39,31,53,39,66,41,98,38,119,41,
            128,34,141,22,151,13,159,14.6),
          c(0,75.66,11,67,22,64,31,60,38,66,52,62,66,65,95,64,
            114,65,122,69,136,66,148,76,159,75.66))
    s,b=_rig(i,HOME,lean,dip,pitch,c(0,0,23,1.8,38,2.31,52,.32,78,1.92,100,1.57,137,.7,159,0),
             far,near,c(5,0,20,1,112,1,132,0),c(49,0,69,1,107,1,119,.79,130,0))
    s.update(blink=max(c(69,0,76,1,95,1,104,0),*(cards._arc(i,k) for k in (14,36,62,120,144))),
             helmet=c(0,0,11,.43,22,-.33,29,0,39,1.03,46,-.5,51,.3,61,0,79,.61,87,-.22,
                      99,.56,111,-.23,122,.61,129,-.33,143,0),
             brow=c(0,0,8,1.09,25,.71,38,.2,50,1.22,64,.72,74,.45,98,.79,110,1.2,
                    123,.21,139,1.02,159,0),
             smile=c(0,0,15,.7,27,0,37,0,47,.67,55,.47,68,.89,81,1,99,.94,110,.57,
                     123,.87,138,.8,159,0),
             gasp=c(21,0,32,.76,42,0,102,0,110,.27,117,0))
    _watch(s,b,c(0,117,23,98,32,78,51,73,69,47,102,48,114,79,128,88,148,150),
           c(0,9,16,-25,24,13,32,43,54,51,78,53,102,54,115,35,130,7,148,21),
           ease(i/8)*ease((159-i)/11))
    return s,b


def pose(clip,i):
    return {SEND:_outbound,CATCH:_keep,RETURN:_return,HOME:_welcome}[clip](i)


def _rest(s,b):
    x,y=b['farHand'][0]
    return x+1-6*s['cup'],y-11


def _launch(clip,i):
    cue,x,y=clip[1:4]
    a,b=_rest(*pose(clip,cue-6))
    t=(i-cue+6)/6
    # One accelerating arc from the heel of the hand to the courier's pivot.
    return mix(a,x,t*(.92+.08*t)), mix(b,y,t)+1.1*sin(pi*t)


def _bug(clip,i,s,b):
    """Return the anchor, size, wing phase, spread, compression and eyelid."""
    cue=clip[1]
    c=lambda *v:curve(i,*v)
    x,y=_rest(s,b)
    phase=i-cue
    size,wing,squash,lid=1,.16,0,0
    if clip==SEND:
        if i>=cue:return
        size=c(13,0,20,.41,27,1.04,33,.94,43,1)
        y+=9*(1-size)
        wing=c(14,.01,27,.61,34,.23,46,.38,57,.12,69,.27,78,1)
        squash=c(17,0,23,.22,29,-.09,38,0,61,0,67,.19,72,0)
        lid=cards._arc(i,41)
    elif clip==HOME:
        if i<cue:return
        size=c(97,1,108,.86,116,.5,124,0)
        y+=8*(1-size)
        wing=c(32,1,38,.18,45,.54,56,.17,82,.03,94,.17,113,.02)
        squash=c(32,0,37,.2,42,-.07,47,0,73,0,82,.13,96,.04,110,0)
        lid=max(cards._arc(i,37),c(67,0,74,1,98,1,106,0))
    else:
        if i<CATCH[1]:return
        phase=i-CATCH[1]
        if i<=64:
            u,v=_perch(s,b)
            t=1-(1-min(1,(i-CATCH[1])/4))**2
            x,y=mix(CATCH[2],u,t),mix(CATCH[3],v,t)
        elif i<84:
            u,v=_perch(*_arrival(64))
            a,d=_rest(*_arrival(84))
            t=(i-64)/20
            x=mix(u,a,t)+14*sin(pi*t)
            y=mix(v,d,t*t*(2-t))-8*sin(pi*t)
        wing=c(34,1,39,.19,44,.36,51,.05,60,.11,67,1,79,.87,85,.24,90,.15)
        squash=c(34,0,38,.23,43,-.08,49,0,60,.14,65,0,80,0,87,.12,93,0)
        lid=max(cards._arc(i,k) for k in (38,56,86))
        if clip==RETURN:
            if i>=cue:return
            if i>=90:
                phase-=2*ease((i-90)/24)
                wing=c(90,.15,99,.43,109,.17,119,.25,132,1)
                squash+=c(115,0,121,.18,127,0)
        else:
            size=c(106,1,112,.83,124,0)
            y+=10*(1-size)
            lid=max(lid,c(103,0,110,1))
    if clip in (SEND,RETURN) and i>=cue-6:
        x,y=_launch(clip,i)
    if size>.025:return x,y,size,phase,wing,squash,lid


def _firefly(phase,wing=1,squash=0,lid=0,tilt=0):
    # Head-on flight keeps both ends identical in either travel direction.
    # Compress about the feet, so the toes stay put on palm and enamel.
    light=.5+.5*cos(phase*pi/12)
    p.oval('11ffb527',0,.5,17.7+light*2.4)
    p.oval('20ffca28',0,.8,11.4+light*1.53)
    p.oval('2bffe457',0,1.1,8.3+light)
    p.move(0,7,tilt,1+.44*squash,1-squash)
    p.move(0,-7)
    flap=cos(phase*pi/4)
    for d in (-1,1):
        p.move(0,0,0,d,1)
        # Two veined wing pairs, with the smaller wing trailing the stroke.
        p.move(4.3,.26,11-wing*(19+17*sin(phase*pi/4)),.63+.25*wing,.86)
        p.path('8acbcc',[0,0,(4,-3,9,-2,9,1),(8,4,3,4,0,1)],1.1,'32304b')
        p.line('bffef7',1.24,3,.93,(7,.16))
        p.end()
        p.move(4.13,-1,-15-wing*(22+32*flap),.62+.42*wing,.74+.26*wing)
        p.path('62c6be',[0,0,(1,-3,3,-6,8,-5),(14,-4,10,2,7,2),(5,3,2,2,0,1)],1.36,'24213b')
        p.poly('b6fff2',1,-.52,(3,-4,8,-6,10,-3),(9,-1,6,1,1,-.52))
        p.line('ffffec',1.34,4,-2.76,(6,-4,8,-3.21))
        p.end()
        p.line(p.INK,1.1,2.2,-4,(2,-7.2,4,-9,5.38,-9.25))
        p.oval('ffbf37',5.52,-9.31,1.25,1.29,1)
        p.oval('633440',2.8,6.17,1.72,.85,.74)
        p.end()
    p.oval('df6021',0,.6,6.1,5.94,1.53)
    p.oval('ffbb22',0,.38,5.59,5.22)
    p.oval('fff45a',0,.74,4.98,4.43)
    p.oval('fffed4',0,.41,4.39,3.42+.63*light)
    for d in (-1,1):
        if lid<.67:
            p.oval('351a39',2.22*d,.85,1,1.6*(1-lid))
        else:
            p.line('351a39',1.04,2.28*d-1.17,1.1,(2.28*d,-.37,2.28*d+1.17,1.1))
    p.line('9d383c',.88,-.91,2.68,(0,3.75,.91,2.68))
    # A green brass collar and a warm rivet, distinct from the repair shade.
    p.path('177577',[-5.2,-2.76,(-4,-8.6,4,-8.6,5.2,-2.76),(2,-1.97,-2,-1.97,-5.2,-2.76)],1.22)
    p.line('93ffe3',1.24,-3.2,-4.85,(-1.44,-6.3,1.33,-5.41))
    p.oval('ffcf30',0,-3.73,1.45,1.38,.81)
    p.box('fffddc',-.84,-4.63,1.37,1.14)
    p.end()
    p.end()


def _shine(x,y,f):
    if f<=0:return
    p.move(x,y,0,f,f)
    p.oval('2affb61e',0,0,6.2)
    p.poly('ffb327',-5,0,(-1,-1),(0,-5.4),(1,-1),(5,0),(1,1),(0,5.4),(-1,1),sw=.97,edge='9e4a29')
    p.poly('ffffcc',-3.1,0,(-.72,-.66),(0,-3.6),(.72,-.66),(3.1,0),(.72,.66),(0,3.6),(-.72,.66))
    p.end()


def _cel(draw):
    def paint():
        p.move(0,26)
        draw()
        p.end()
    image=p.render(52,-26,paint).crop((0,0,104,104))
    l,t,r,d=image.getbbox()
    assert min(l,t,104-r,104-d)>0
    return image


@lru_cache(maxsize=144)
def _lamp(size,phase,wing,squash,lid,tilt=0):
    def draw():
        p.move(0,0,0,size,size)
        _firefly(phase,wing,squash,lid,tilt)
        p.end()
    return _cel(draw)


def air():
    folder=ROOT/'air'
    bank=Bank(folder)
    flight=[bank.add(_lamp(1,i,1,0,0),True) for i in range(24)]
    trail=[bank.add(_cel(lambda:_shine(0,0,.68+.27*cos(pi*i/4))),True) for i in range(8)]
    bank.close()
    dump(folder/'tracks.json',dict(firefly=flight,trail=trail))


def _palm(s,b):
    # Turn an open hand almost edge-on before the underlying fist takes over.
    f=s['palm']
    p.ctx.saveLayerAlpha(None,round(255*ease(f*3)))
    firefly._palm(dict(s,palm=.62+.38*f),b)
    p.ctx.restore()


def _cup(s,b):
    # The near fingers curl in front of the little feet while the far palm
    # stays behind. Keep the fingertips on the wrist during an interruption.
    f=s['cup']
    x,y=b['nearHand'][0]
    u,v=b['nearArm'][0]
    p.ctx.saveLayerAlpha(None,round(255*ease(f*3)))
    for color,w in ((p.INK,13.9),('cd673f',11.3),('ffb569',9.6)):
        p.line(color,w,u,v,(x,y))
    p.move(x,y,-9*(1-f),.76+.24*f,.8+.2*f)
    p.path('cb653e',[-7,-2,(-8,-8,-2,-11,2,-6),(5,-4,9,-5,12,-8),
           (16,-11,19,-5,15,0),(11,5,4,9,-3,6),(-8,4,-8,.6,-7,-2)],1.62)
    p.path('ffb572',[-6,-2,(-7,-7,-2,-9,1,-5),(5,-2,11,-4,13,-7),
           (17,-10,16,-2,11,.89),(6,4,-4,7,-6,-2)])
    p.path('ffbb6d',[-6,-2,(-6,-7,-3,-10,1,-9),(6,-9,7,-4,3,-4),
           (1,-4,1,1,-4,1)],1.19,'b35636')
    p.line('ffe49f',1.64,-3,-6.9,(-1,-8,1,-7.6))
    p.line('ffecae',1.68,5.83,-3.33,(10,-3.8,11,-4.7,14,-6.7))
    for d in (6.5,10.1):p.line('b75038',1.01,d,2.6-(d-6.5)*.36,(d-1,-.34))
    p.end()
    p.ctx.restore()


def _heart(i):
    c=lambda *v:curve(i,*v)
    size=c(79,0,89,1.11,95,.8,102,1.02,116,.9,124,.56,132,0)
    if not size:return
    x=c(79,62,91,83,104,89,116,86,132,91)
    y=c(79,56,94,43,108,27,124,11,132,5)
    _shine(x+10,y+4,.56*receive._pulse(i,99,6,10))
    _shine(x-8,y-7,.65*receive._pulse(i,108,6,8))
    p.move(x,y,c(79,-17,94,10,106,-5,126,13),size,size)
    p.oval('23ff7226',0,-.36,12.5)
    p.poly('e13453',-7,-5,(-5,-5),(-5,-7),(-1,-7),(-1,-5),(1,-5),
           (1,-7),(5,-7),(5,-5),(7,-5),(7,0),(5,0),(5,2),(3,2),(3,4),
           (1,4),(1,6),(-1,6),(-1,4),(-3,4),(-3,2),(-5,2),(-5,0),(-7,0),sw=1.52,edge='61203c')
    p.poly('ff7072',-5.9,-.5,(-5.9,-4.2),(-4,-4.2),(-4,-6),(-2,-6),
           (-2,-4),(2,-4),(2,-6),(4,-6),(4,-4.3),(5,-4.3),(5,-2),(0,2.9))
    p.box('fff4ce',-4.7,-4.37,2.4,2.3)
    p.end()


def _light(clip,i,s,b,bug):
    # Independent reflected light, so the amber stays on skin for a beat
    # after takeoff and never becomes a clickable rectangle around the bug.
    if bug:
        x,y,size,phase=bug[:4]
        power=min(1,size)*(.81+.19*cos(phase*pi/12))
        touch=ease(abs(i-clip[1])/7)
        if clip==RETURN:touch*=ease((i-CATCH[1])/7)
        f=power*touch
        p.oval('%02xffae39'%round(28*f),x,y,18.8*size)
        p.oval('%02xffde44'%round(37*f),x,y,13.1*size)
    elif clip in (SEND,RETURN) and 0<=i-clip[1]<9:
        x,y=clip[2:4]
        power=ease((9-i+clip[1])/9)
    else:return
    if clip in (CATCH,RETURN) and i<=69:
        u,v=_perch(s,b)
        f=power*ease((70-i)/7)
        p.move(u,v+7,s['pitch'])
        p.oval('%02xffbb2a'%round(68*f),-4,0,9.3,2.92)
        p.line('%02xffffc2'%round(238*f),1.84,-10,-.92,(-5,-1.47,.1,-.4,3,1.65))
        p.end()
        for j,(dx,dy) in enumerate(((14,-4),(-12,-10),(11,-12))):
            _shine(u+dx,v+dy,.76*receive._pulse(i,41+4*j,5,7))
    if s['palm']>0:
        u,v=b['farHand'][0]
        f=s['palm']*power*ease(1-hypot(x-u,y-v+11)/24)
        p.oval('%02xffba29'%round(72*f),u+.6,v-4,9,4.6)
        p.line('%02xffffab'%round(240*f),1.83,u-3,v-4.27,(u+1,v-2,u+8,v-5.26))
    u,v=receive._head(s,b,25,8)
    f=power*ease(1-hypot(x-u,y-v)/48)
    p.move(u,v,s['pitch'])
    p.oval('%02xff792a'%round(87*f),0,1,6,3)
    p.line('%02xffffb4'%round(187*f),1.42,2,-1,(4,-1,4,.57))
    p.end()


def _layer(name,z,draw,top=-1):
    def paint():
        p.move(0,-top)
        draw()
        p.end()
    image=p.render(136,-24,paint)
    box=image.getbbox()
    if not box:return
    l,t,r,d=box
    assert 0<l and r<272 and 0<t and d<204,(name,box)
    return name,z,l-48,t+2*top,image.crop(box)


def layers(clip,i,who,start):
    s,b=start
    yield _layer('prop_'+who+'Shadow',1,lambda:forge._shadow(b),0)
    yield _layer(who,3,lambda:pickup.draw(p,b,s))
    if s['palm']:yield _layer(who+'_palm',4,lambda:_palm(s,b))
    bug=_bug(clip,i,s,b)
    if bug or (clip in (SEND,RETURN) and 0<=i-clip[1]<9):
        yield _layer('fx_lantern',5,lambda:_light(clip,i,s,b,bug),-21)
    if bug:
        x,y,size,phase,wing,squash,lid=bug
        # Follow the tangent of the curved bill, easing in and out in flight.
        tilt=0
        if clip in (CATCH,RETURN) and i<70:
            tilt=(26+s['pitch'])*ease((i-34)/4)*ease((70-i)/6)
        image=_lamp(size,phase%24,wing,squash,lid,tilt)
        rect=image.getbbox()
        if rect:
            if i==clip[1]:
                assert (x,y)==clip[2:4] and image.tobytes()==_lamp(1,0,1,0,0).tobytes()
            yield 'prop_lantern',6,round(x*2)-52+rect[0],round(y*2)-52+rect[1],image.crop(rect)
    if s['cup']:yield _layer(who+'_cup',7,lambda:_cup(s,b))
    if clip==HOME and 79<i<132:yield _layer('fx_heart',8,lambda:_heart(i),-18)


def _lift(bank,who,start,targets,last):
    steps=[]
    for n in range(1,9):
        s,b=handoff.transition(start,targets[n],n)
        # Clear the bib before rotating the back hand into its dangling pose.
        clear=ease((69-start[1]['farHand'][0][0])/20)*start[0]['palm']*sin(pi*n/8)
        if clear and n<8:
            tap._arm(s,b,'far',4*clear,clear,11*clear,-2*clear,s['farWrist'])
        sig=handoff.signature(s,b)+[s['smile']*5,s['gasp']*5,s['helmet'],s['brace']*6,
                                    s['nearWrist']*.13,s['farWrist']*.13]
        if n not in last or any(abs(a-z)>.78 for a,z in zip(sig,last[n][0])):
            body=handoff.render(bank,who,3,lambda:pickup.draw(p,b,s))
            assert body
            last[n]=sig,body
        parts=[last[n][1]]
        for key,z,draw in [('palm',4,_palm),('cup',7,_cup)]:
            s[key]=start[0][key]*ease((6-n)/5) if n<5 else 0
            if s[key]:
                hand=handoff.render(bank,who+'_'+key,z,lambda:draw(s,b))
                if hand:parts.append(hand)
        steps.append(dict(parts=parts,hands=receive._hands(b)))
    return dict(start=receive._hands(start[1]),steps=steps)


def _pack(folder,clip,who,targets):
    length,cue,x,y,branch,peak=clip
    if clip in (SEND,RETURN):assert _launch(clip,cue)==(x,y)
    bank=Bank(folder)
    lifts=Bank(folder/'Pickup')
    frames,steps,last=[],[],{}
    for i in range(length):
        start=pose(clip,i)
        row=[]
        for item in layers(clip,i,who,start):
            if not item:continue
            name,z,l,t,image=item
            assert -48<l and l+image.width<224 and -128<t and t+image.height<=202,(folder,i,item)
            row.append(dict(name=name,id=bank.add(image,True),x=l,y=t,z=z))
        frames.append(row)
        steps.append(_lift(lifts,who,start,targets,last))
    bank.close()
    lifts.close()
    assert frames[0]==frames[-1]
    dump(folder/'tracks.json',dict(ordinary=frames,encore=frames))
    dump(folder/'Pickup'/'tracks.json',dict(ordinary=steps,encore=steps))
    dump(folder/'timing.json',dict(branch=branch,peak=peak))
    dump(folder/'socket.json',dict(cue=cue,x=x,y=y,angle=0,scale=1))
    return frames,steps


def pack(skin):
    if skin=='air':return air()
    who,_=identities.install_art(skin)
    targets=pickup.clips(cards.home)['pickup']
    if who=='xiaoman':
        _pack(ROOT/skin/'send',SEND,who,targets)
        _pack(ROOT/skin/'reply',HOME,who,targets)
    else:
        a,b=_pack(ROOT/skin/'catch',CATCH,who,targets)
        c,d=_pack(ROOT/skin/'reply',RETURN,who,targets)
        assert a[:90]==c[:90] and b[:90]==d[:90]


if __name__=='__main__':
    pack(sys.argv[1])
