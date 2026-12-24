"""A-Liu's pocket gum. 60 Hz, right-facing local rig in desktop points.
The mouth, hand, film and stretch all use the same two animated sockets.
"""
from math import cos, sin, pi, radians
import identities
import ink as p
import cards
import tap
import carry
from freight import _add
from performance import curve, ease, mix

LENGTH=222
BRANCH=103
PEAK=133


def _pose(i,extra):
    c=lambda *k:curve(i,*k)
    # Lock all common tangents through the decision frame. The initial
    # mouthful has two little chews before the intake of breath.
    take=c(1,0,12,.28,21,.71,32,1,37,1,53,0)
    chew=c(38,0,43,1,47,.11,51,.74,56,0)
    puff=c(53,0,61,.87,70,.43,81,.95,93,.63,103,.78,107,.78)
    lean=c(0,0,10,-2.1,19,4.6,32,7,42,1.12,55,2.61,63,-6,80,1.85,98,-4,103,-4.65)
    dip=c(0,0,10,.62,19,2.43,31,-.71,43,1.1,55,.78,62,-1.1,74,1.31,97,-.34,103,0)
    pitch=c(0,-3,9,1.3,18,7,29,-2,36,-5.8,48,-.7,55,-1.5,62,-8,
            74,.38,85,-3.2,98,-4.63,103,-4.1)
    look=c(0,0,6,.27,14,.83,27,.67,34,.3,42,.05,54,-.27,68,.84,89,.57,103,.48)
    gaze=c(0,0,7,-10,13,-9.7,23,-4.4,31,-3,43,-.9,54,-5,66,-1.8,78,-.12,103,.08)
    blink=cards._arc(i,19)+cards._arc(i,38)+cards._arc(i,60)
    hat=c(0,0,13,.37,25,-.29,33,.45,40,-.47,49,.22,63,.58,68,-.42,73,0)
    brow=c(0,0,7,.74,23,-.28,31,.58,48,.11,57,-.33,68,.57,91,.32,103,.67)
    grin=c(0,0,8,.61,27,.28,39,.47,49,.25,56,0)
    radius=c(60,0,66,4.35,72,6.1,79,5.64,89,14.13,96,17.15,100,16.44,103,16.61)
    clean=shock=0
    if i>BRANCH:
        if extra:
            puff=c(103,.78,111,1,119,.63,127,.96,131,0)
            radius=c(103,16.61,110,18.4,119,25.2,123,24.42,129,27.33,130,25.7,133,0)
            lean=c(103,-4.65,114,-6.4,126,-11.73,130,-10.3,135,-16.83,
                   143,-3.7,152,4.4,161,.31,172,6.82,177,-3.31,187,2.4,204,-1,221,0)
            dip=c(103,0,118,1.15,127,2.82,136,1.1,144,5.83,151,2.33,160,.9,
                  172,2.4,178,-1.13,186,1.34,201,.27,211,-.47,221,0)
            pitch=c(103,-4.1,119,-1.73,128,-3.77,135,-12.2,144,8.15,153,2.2,170,6.7,
                    179,-4.75,188,3.93,199,-4.68,209,-2.72,221,-3)
            hat=c(104,0,126,.51,131,.14,136,-2.51,145,2.24,151,-.81,156,.26,
                  163,0,175,.29,180,-.97,186,.54,195,0)
            look=c(103,.48,118,.26,127,.15,134,-.48,150,.79,165,.65,182,.74,
                   193,.89,204,.11,221,0)
            gaze=c(103,.08,112,-.27,125,.25,148,-1,160,-5,173,-8.19,183,-9.4,
                   198,-5.14,205,-9.3,216,.07,221,0)
            blink=c(128,0,132,1,143,1,149,.28,154,.08,161,0,172,.07,177,.94,
                    182,0,192,.14,199,.52,205,.08,214,0)
            brow=c(103,.67,122,.93,130,1,136,-.79,145,-.31,157,.83,174,-.23,
                   181,.86,190,.57,203,.83,221,0)
            grin=c(168,0,179,.22,191,1,202,.82,221,0)
            shock=c(128,0,135,1,151,.51,164,0)
            clean=c(135,0,147,.51,155,1,175,1,186,.91,195,.51,208,0)
        else:
            puff=c(103,.78,115,.46,129,.74,139,.41,148,0)
            radius=c(103,16.61,116,18.52,123,17.92,132,19.71,138,16,147,5.5,153,0)
            lean=c(103,-4.65,119,-6.17,135,-3.4,149,5.11,158,-3.54,
                   166,-1.06,181,3.14,192,.42,205,-2.41,221,0)
            dip=c(103,0,124,.54,135,-.54,149,3.6,159,-.63,174,.85,188,.13,
                  200,1.08,213,-.43,221,0)
            pitch=c(103,-4.1,124,-5.28,137,-2.34,149,6,158,-8.45,171,-2.3,
                    181,.3,193,-2.74,203,-5.76,221,-3)
            look=c(103,.48,118,.27,138,.68,151,.73,162,-.06,181,.6,203,.1,221,0)
            gaze=c(103,.08,117,-.1,133,.13,145,-2.61,155,-.44,168,-8.69,
                   177,-8.13,188,-.29,204,-1.55,221,0)
            blink=cards._arc(i,113)+cards._arc(i,152)+cards._arc(i,198)
            brow=c(103,.67,130,.37,146,-.12,161,.91,176,.24,194,.82,221,0)
            grin=c(151,0,165,.83,174,.59,196,.94,221,0)
            hat=c(137,0,149,1,156,-.48,166,.21,177,0)
            clean=c(162,0,177,1,186,.84,204,0)
    # Keep both soles planted as the pelvis counterbalances the bubble.
    s,b=tap._stance(carry.HOME,-.13*lean,dip,lean,.97*puff+shock,.79*lean,
                   dip*1.31+.83*chew-.47*puff,pitch)
    s.update(look=look,alert=gaze,helmet=hat,brow=brow,blink=blink,
             smile=grin,surprise=c(22,0,31,.82,36,.71,40,0)+shock*.71,
             mouth=chew*.66)
    hx,hy=b['head'][0]
    a=radians(pitch)
    lip=(hx+12*cos(a)-(14+.52*brow)*sin(a),hy+12*sin(a)+(14+.52*brow)*cos(a))
    # Reach for the front pocket. The last part of the arc is constrained
    # by the mouth socket, including the dip while taking a bite.
    wx=c(0,14.6,10,19.52,17,39.1,23,43.88,31,48,38,45,47,23.36,
         54,13.7,65,14.41,81,12.64,103,12.2)
    wy=c(0,75.66,10,70,17,70.1,24,58.8,32,53,39,51,49,69.73,
         58,76.47,71,74.63,91,77.21,103,75.66)
    eat=c(19,0,32,1,36,1,48,0)
    wx=mix(wx,lip[0]-5,eat)
    wy=mix(wy,lip[1]+7,eat)
    if i>BRANCH:
        wx=12.2+2.4*ease((i-103)/39)-shock*6.39
        wy=75.66-9.6*shock
        if extra:
            pull=c(155,0,165,.36,175,1,190,1)
            wx=mix(wx,mix(lip[0]-13,17,pull),clean)
            wy=mix(wy,mix(lip[1]+7,57,pull),clean)
        else:
            wx=mix(wx,lip[0]-11,clean)
            wy=mix(wy,lip[1]+8,clean)
    fold=max(take,clean)
    tap._arm(s,b,'near',.41*(wx-14.6)+3.2*fold,
             .25*(wy-75.66)+6.25*fold,wx-14.6,wy-75.66,-53*fold)
    tap._arm(s,b,'far',.26*lean+4.2*shock,dip-.83*puff-5*shock,
             .29*lean-.45*puff+10.16*shock,.4*dip-3.17*fold-2.8*puff-19*shock,23*shock)
    return s,b,lip,(wx+5,wy-7),fold,puff,radius


def _puff(s,b,puff):
    # Full cheeks, the near fold and the pursed lip replace the grin
    # while he is actually blowing. Everything follows the head rotation.
    p.move(*b['head'][0],s['pitch'])
    p.oval('ffbf7d',12,15,12.8,6.18)
    p.oval('ffb06b',2.81-1.16*puff,14.4,7.9+1.85*puff,5.3+1.64*puff)
    p.path('ffc180',[-4,12,(-3,9,3,9,7,11),(8,15,1,18,-4,15)])
    p.line('de794f',1.06,6.97,11.43,(9.47,14.1,8.62,16.34,7.27,17.64))
    for j in range(3):
        p.line('f47f60',1.03,-4+j*2.14,11.6,(-5+j*2.14,13.68))
    p.move(12,14+.52*s['brow'])
    p.oval('f59663',.9,.24,3.82,3.35)
    p.oval('853545',1.27,0,2.43,2.23,1.13)
    p.oval('ff8492',1.35,1.01,1.21,.57)
    p.end()
    p.end()


def _gum(x,y,r):
    p.move(x,y,0,r,r)
    p.oval('de5680',0,0,4.26,3.54,1.23)
    p.oval('ff91b2',.2,-.57,3.47,2.4)
    p.oval('fff3eb',1.36,-1.7,1.59,.75)
    p.end()


def _bubble(i,lip,r,reflection=0):
    # The film is translucent at the centre, with a darker meniscus at
    # the lower edge and two reflected lights sliding across the tension.
    sway=sin((i-69)*.16)
    scale=r/20
    x=lip[0]+.91*r
    y=lip[1]-r*(.37+.053*sway)
    p.move(x,y,(-8+4.4*sway)*(1-2*reflection),scale,scale*(1+.038*sin(i*.29)))
    p.oval('98ff6caa',0,0,20,20,1.59,'ed803257')
    p.path('a9ed4288',[-19,-3,(-16,17,12,21,19,2),(16,24,-18,27,-19,-3)])
    if reflection==0:
        _lights(sway)
    else:
        # A second highlight takes over as the film turns towards the catcher.
        for sign,alpha in [(1,1-reflection),(-1,reflection)]:
            if not alpha:continue
            p.ctx.saveLayerAlpha(None,round(255*alpha))
            p.move(0,0,0,sign,1)
            _lights(sway)
            p.end()
            p.ctx.restore()
    p.end()


def _lights(sway):
    p.path('73ffcbdf',[-18,-4,(-15,-18,1,-23,14,-13),(4,-16,-8,-13,-18,-4)])
    p.line('ffe1e4',1.32,-16,-8,(-12,-16,-4,-19,2,-18))
    p.move(sway*.87,-.91*sway)
    p.path('fff8ec',[-13,-7,(-12,-12,-7,-15,-5,-13),(-4,-11,-8,-11,-10,-7),
                        (-11,-5,-14,-5,-13,-7)])
    p.oval('fff6f1',-14,-2,1.47,1.73)
    p.oval('fff4ef',11,10,1.44,1.12)
    p.end()
    p.line('ffd0dc',1.22,9,15,(15,12,17,8,18,4))
    p.line('ffb8d3',1.42,-6,17,(-2,18,2,18,5,17))


def _splat(i,s,lip,pinch):
    # Air escapes first, then the film catches on the cheek. Stretch
    # between the two sockets until the sticky thread recoils into the hand.
    c=lambda *k:curve(i,*k)
    f=c(130,0,133,1.06,136,.93,141,1,155,1,165,.71,172,.25,176,0)
    if i>=155:
        x,y=pinch
        u,v=lip
        w=c(155,4.3,164,3.11,171,.82,175,.48)
        trail=c(155,0,165,1.34,171,2.44,174,.95,179,0)
        u=mix(u,x,ease((i-173)/7))
        v=mix(v,y,ease((i-173)/7))
        mid=((u+x)/2,(y+v)/2+trail)
        p.line('a93463',2*w+1.57,x,y,(*mid,u,v))
        p.line('ff81ac',2*w,x,y,(*mid,u,v))
        if i<=173:_gum(x,y,c(154,0,166,.66,174,.86))
    if f<=0:return
    p.move(*lip,s['pitch']+4*sin((i-130)*.52),f,f)
    p.path('dc4678',[-19,-7,(-17,-10,-11,-6,-7,-8),(-2,-12,5,-10,9,-8),
                     (13,-9,21,-11,19,-4),(17,0,20,4,16,6),
                     (14,8,12,5,11,7),(10,9,11,14,7,14),(3,14,4,9,1,9),
                     (-3,11,-6,8,-10,8),(-13,12,-17,10,-16,6),
                     (-15,1,-24,1,-19,-7)],1.48,'83274b')
    p.path('ff8cb0',[-18,-6,(-15,-8,-11,-4,-6,-7),(2,-11,8,-5,16,-8),
                     (20,-7,15,-2,16,3),(12,3,10,1,8,7),(5,12,4,6,2,6),
                     (-1,8,-6,5,-9,5),(-14,6,-12,1,-16,-1)])
    p.line('ffe2e4',1.79,-12,-4,(-8,-4,-6,-6,-2,-6))
    p.oval('fff6f5',2,-6,1.42,.91)
    p.line('ffc2cf',1.31,10,-4,(14,-5))
    p.end()


def _burst(i,lip):
    for n,a in enumerate((-2.63,-2.21,-1.45,-.93,-.43,.21,.69,1.31,2.09,2.7)):
        f=(i-130-n%3)/(12+n%4*2)
        if not 0<f<1:continue
        d=13+26*(1-(1-f)**2)
        u=lip[0]+8+d*cos(a)
        v=lip[1]-4+d*sin(a)+12*f*f
        k=sin(pi*f)**.71
        p.move(u,v,a*180/pi,k,k)
        if n%3:
            p.oval('ff82ad',0,0,3.49,1.87,1.13,'9c3355')
            p.oval('ffedeb',-.79,-.4,1.14,.58)
        else:
            p.poly('ffe876',-3,-.48,(3,-2.7),(5,1.38),(-2,1.71),sw=1.11)
        p.end()


def layers(i,boost):
    assert 0<=i<LENGTH
    extra=bool(boost and i>BRANCH)
    s,b,lip,pinch,fold,puff,radius=_pose(i,extra)
    out={}
    def put(name,z,draw,opacity=1):
        def paint():
            p.move(-40,0)
            draw()
            p.end()
        _add(out,name,40,z,paint,top=0 if name.endswith("Shadow") else -14,width=160,visible=opacity)
    def shade():
        p.oval('36201831',b['spine'][0][0]+1,96.86,30,3.25)
        for k in ('far','near'):
            p.oval('58201831',b[k+'Boot'][0][0]+1,98-(k=='far'),13,1.57)
    def worker():
        p.arm(b,s,'far')
        for k in ('far','near'):p.leg(b,s,k)
        p.body(b,s)
        p.arm(b,s,'near')
        p.face(b['head'][0],s)
        f=ease(2.31*puff)
        if f:
            p.ctx.saveLayerAlpha(None,round(255*f))
            _puff(s,b,puff)
            p.ctx.restore()
    put('prop_aliuShadow',1,shade)
    put('aliu',4,worker)
    if radius>.05:
        put('prop_bubble',8,lambda:_bubble(i,lip,radius))
    if extra and 130<i<=180:
        put('prop_gum',9,lambda:_splat(i,s,lip,pinch))
    if extra and 130<i<152:
        put('fx_burst',12,lambda:_burst(i,lip))
    # The hand passes the edge of the chin before closing on the gum.
    if fold:
        def fingers():
            u,v=b['nearHand'][0]
            mask=p.sk.Path()
            mask.addCircle(u,v,10.76)
            p.ctx.clipPath(mask)
            p.arm(b,s,'near')
        put('aliu_hand',10,fingers,ease((fold-.25)*2))
    if 13<i<36:
        put('prop_piece',11,lambda:_gum(*pinch,curve(i,13,0,18,1,30,1,36,0)))
    if extra and 173<i<198:
        put('prop_piece',11,lambda:_gum(*pinch,curve(i,173,.82,179,1,190,.87,198,0)))
    return out
