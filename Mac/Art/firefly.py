"""Xiaoman mends a firefly's crooked shade. Stage points, 60 Hz, Y down."""
from math import cos, sin, radians, pi, hypot, floor
import cards, tap, carry
import ink as p
from freight import _add
from performance import curve, ease, mix, ik

LENGTH=264
BRANCH=112
PEAK=155
CATCH=52
RELEASE=176


def _palm_at(i,extra):
    # The hand gives with the weight of the landing. Its last upward scoop
    # imparts the takeoff velocity, then the empty wrist follows through.
    def c(*v):return curve(i,*v)
    return (c(0,67.4,12,66.1,23,69.8,37,81,46,79.7,52,80.4,58,79.8,
              65,75,76,67.9,88,67.4,98,68,110,68.7,124,72,139,77,
              151,76.4,164,76.9,171,74.1,178,79.5,185,77.4,208,69,228,68,246,66,263,67.4)
            +extra*c(114,0,123,-2.5,132,3.18,151,4.1,167,-2,176,0),
            c(0,76.16,11,74,19,78,33,59,42,62.3,49,58.8,52,59.9,56,66.8,
              62,61.2,69,65.1,77,66.8,92,66.1,99,67.6,106,65.8,117,65.4,
              129,62.1,138,56.6,149,58.4,161,56.8,170,62.7,178,48.3,
              183,46.2,191,54.1,204,58.1,222,73.6,230,76.9,245,74.5,263,76.16)
            +extra*c(114,0,124,4,131,-3.4,138,6.12,154,4.5,167,.8,176,0))


def _flight(i,extra):
    def c(*v):return curve(i,*v)
    x,y=_palm_at(i,extra)
    x+=2
    y-=12
    if i<CATCH:
        # A weak first loop, a sputter, then an accelerating fall.
        u=max(0,(i-38)/(CATCH-38))
        x=c(0,99,11,85,22,64,29,77,38,91,44,89,CATCH,82.4)
        y=c(0,13,8,21,18,-7,23,-9,32,16,38,12)+35.9*u*u
    elif i>RELEASE:
        u=ease((i-RELEASE)/8)
        if extra:
            x=mix(x,c(176,79,183,88,193,71,205,25,214,14,227,47,244,93),u)
            y=mix(y,c(176,39,184,9,195,-15,206,-6,213,17,225,-20,244,-35),u)
        else:
            x=mix(x,c(176,79,185,90,198,80,207,87,220,73,230,84,244,95),u)
            y=mix(y,c(176,39,186,14,197,21,209,5,221,10,230,-13,244,-28),u)
    return x,y


def _tilt(i):
    return curve(i,0,-21,11,-38,23,-19,35,-33,47,-18,55,-41,61,-24,
                 66,-32,76,-30,82,-29,89,-20,93,-24,99,4,102,-2,108,0)


def _lip(i,x,y):
    a=radians(_tilt(i))
    return x-8.4*cos(a),y-2.45-8.4*sin(a)


def _arm(i,s,b,key,x,y,roll,bend):
    # Start with the projected lengths of her own arm. The elbow passes
    # through extension as the supporting hand rolls from fist to palm.
    shoulder,elbow=b[key+'Sleeve']
    wrist=b[key+'Hand'][0]
    a,d=(14.99,14.77) if key=='near' else (15.27,13)
    reach=hypot(x-shoulder[0],y-shoulder[1])-a-d
    stretch=.25*(reach+hypot(reach,1.62))
    u,v=ik(shoulder,(x,y),a+stretch,d+stretch,bend)
    f=ease(i/10)*ease((LENGTH-1-i)/10)
    tap._arm(s,b,key,(u-elbow[0])*f,(v-elbow[1])*f,x-wrist[0],y-wrist[1],roll)


def _pose(i,boost):
    """The same body and wrist sockets also start an interrupted pickup."""
    extra=bool(boost and i>BRANCH)
    def c(*v):return curve(i,*v)
    def pulse(at,rise,fall):return c(at-rise,0,at,1,at+fall,0)
    recoil=extra*pulse(134,9,16)
    chase=extra*c(146,0,157,1,174,.63,189,1,203,.8,215,1,232,0)
    press=pulse(99,6,8)
    lean=c(0,0,10,2,22,-5.4,29,-2,41,6.2,49,4.6,56,11.7,64,4.2,
           76,2,88,3.5,96,4.2,102,.8,117,3.7,128,6.7,140,-3.4,154,.7,
           169,5.9,178,-1.3,188,-4,201,4.2,218,2.5,231,-2.2,246,1.8,263,0)
    lean-=7.2*recoil+chase*c(146,0,159,6,175,9,194,5,210,9,226,0)
    dip=c(0,0,10,1.11,21,-.33,33,1.3,46,.08,52,.89,57,4.42,63,.32,
          71,1.72,83,1.04,92,1.86,100,2.53,108,.37,119,1.27,130,2.63,
          140,-.47,153,1.23,162,.56,171,3.03,180,-.83,189,1.37,203,.38,
          216,1.68,228,-.42,241,1.02,252,-.19,263,0)+recoil*.93+1.21*chase
    pitch=c(0,-3,9,-5,23,-12.7,30,-9,42,-.14,49,-2.14,57,7,64,.8,
            79,7.56,88,4.5,95,9,103,3.9,116,7,123,6.4,135,-3.7,144,1.4,
            153,5.8,161,-1,171,4.5,180,-8,189,-11,201,-4,213,-7.3,
            223,-5.3,235,-11.4,249,-1.25,263,-3)
    pitch+=extra*c(121,0,132,-8,140,5,152,-10,164,3.61,177,15,189,18,199,-7,
                   211,4,216,6,227,-2,239,0)
    flinch=1.42*recoil+1.45*pulse(56,5,9)+.82*pulse(181,9,14)
    s,b=tap._stance(cards.home,-.18*lean,dip,lean,flinch,.68*lean-1.26*chase,
                    1.22*dip+press-.32*flinch,pitch)
    smile=c(20,0,31,.48,42,0,57,0,65,.33,74,0,101,0,110,.61,121,0,
            136,0,148,.94,156,.67,170,.84,181,0,193,.57,208,.89,219,.38,
            235,1,244,.67,263,0)
    if extra:
        smile*=1-pulse(145,12,17)
    blink=max(cards._arc(i,k) for k in (12,55,71,100,132,156,172,191 if extra else 201,247))
    s.update(sway=-.047*lean,turn=.029*lean,blink=blink,
             helmet=c(0,0,13,.4,24,-.52,33,.3,49,.05,57,.96,64,-.47,70,.22,
                      74,0,97,-.31,101,.71,108,0,130,.4,140,-.47,149,.23,
                      156,0,172,.83,179,-.37,191,.53,202,0,236,.42,245,-.23,258,0)
                    -.9*recoil+extra*pulse(142,6,8),
             brow=c(0,0,7,.86,20,1.06,32,.58,42,-.64,53,.87,60,.2,77,-.99,
                    93,-.76,106,.92,115,.23,122,-.69,137,1,152,.59,169,-.09,
                    185,1.21,204,.27,216,.82,233,.4,263,0),
             smile=smile,surprise=max(.67*pulse(19,13,10),.85*pulse(51,10,12),
                    (.98 if extra else .52)*pulse(134,10,14),.61*pulse(182,9,11)),
             brace=.45*pulse(77,25,50))
    # Look a beat ahead of the gliding lamp. During the encore a petal
    # catches her attention at the left braid before she looks back up.
    u,v=_flight(i+2,extra)
    if extra:
        f=c(143,0,159,1,185,1,197,0)
        u=mix(u,c(143,78,156,30,170,5,186,21),f)
        v=mix(v,c(143,40,156,-13,174,35,187,54),f)
    x,y=b['head'][0]
    a=radians(pitch)
    dx=(u-x)*cos(a)+(v-y)*sin(a)-9.4
    dy=(v-y)*cos(a)-(u-x)*sin(a)-.7
    r=max(12,hypot(dx,dy))
    attention=c(0,0,9,1,231,1,245,.67,256,0)
    s['look']=max(-.34,(.72+2.82*dy/r)/3.26)*attention
    s['alert']=min(0,(4.29*dx/r-4.25+1.03*s['look'])/.64)*attention

    wx,wy=_palm_at(i,extra)
    palm=c(17,0,28,.64,36,1,183,1,204,.63,223,0)
    _arm(i,s,b,'far',wx,wy,-31*palm,2*ease((i-16)/11)*ease((228-i)/11)-1)
    # The pointing fingertip rests on the tilted left rim. One short
    # failed push precedes the click into the horizontal detent.
    grip=c(61,0,71,.57,78,1,105,1,122,0)
    finger=c(56,0,67,.71,76,1,105,1,117,.43,128,0)
    rimX,rimY=_lip(i,wx+2,wy-12)
    left=c(0,14.6,14,13.7,26,17.5,44,11,54,19,65,32,78,46,104,42,117,31,
           127,21,142,14,158,18,173,12,183,16.2,199,14.2,211,18,230,13,247,17,263,14.6)
    height=c(0,75.66,17,72.4,34,77.21,48,70,57,73.16,66,67,75,62,90,59,
             105,60,117,68.7,132,72.6,144,76,165,72,179,75.9,193,73.1,211,76.5,240,73.1,263,75.66)
    left=mix(left,rimX-10.7,grip)-7.82*recoil-2.22*chase
    height=mix(height,rimY+6.46,grip)-13.1*recoil-10.32*chase
    _arm(i,s,b,'near',left,height,0,1)
    s.update(palm=palm,finger=finger,gasp=s['surprise'])
    return s,b


def _worker(s,b):
    p.arm(b,dict(s,sway=s['farWrist']/5),'far')
    p.leg(b,s,'far')
    p.leg(b,s,'near')
    p.body(b,s)
    p.arm(b,dict(s,sway=0),'near')
    p.face(b['head'][0],s)


def _palm(s,b):
    f=s['palm']
    if not f:return
    x,y=b['farHand'][0]
    u,v=b['farArm'][0]
    p.ctx.saveLayerAlpha(None,round(255*ease(6*f)))
    u,v=mix(x,u,ease(f)),mix(y,v,ease(f))
    p.line(p.INK,14.66,u,v,(x,y))
    p.line('d47940',11.57,u,v,(x,y))
    p.line('ffb46e',6.57,u,v-1.24,(x,y-1.39))
    p.move(x,y,33*(1-f),.62+.38*f,.78+.22*f)
    p.path('de7a42',[-8,-2,(-10,-8,-6,-11,-3,-7),(-1,-5),
           (4,-5,8,-5,11,-8),(15,-9,16,-5,13,-1),
           (10,5,3,9,-3,7),(-9,6,-10,3,-8,-2)],1.64)
    p.path('ffb368',[-7,-3,(-8,-9,-5,-9,-3,-6),(-1,-4),
           (4,-3,9,-6,11,-7),(16,-7,12,0,6,3),(-3,7,-7,2,-7,-3)])
    p.line('ffdb92',1.74,-6,-6,(-4,-3,3,-2,11,-6))
    for dx in (3.2,7.2):
        p.line('bc5737',1.08,dx,3,(dx+.1,.46,dx-1.59,-.28))
    p.path('ffb66b',[-5,-4,(-5,-11,2,-8,1,-4),(0,-1,-4,.4,-5,-4)],1.02,'a95136')
    p.line('ffdf96',.97,-3.6,-5.68,(-1.77,-6.21))
    p.end()
    p.ctx.restore()


def _finger(s,b):
    f=s['finger']
    if not f:return
    x,y=b['nearHand'][0]
    p.ctx.saveLayerAlpha(None,round(255*ease(2*f)))
    p.move(x,y)
    tip=4+6.7*f
    p.path('fdaf67',[-5,-3,(-5,-7,-1,-8,3,-8),(tip,-8),
           (tip+3.8,-8,tip+3.67,-2.7,tip,-2.5),(6,-2),
           (11,2,6,7,2,7),(-1,8,-6,6,-6,3)],1.37)
    p.line('ffde99',1.57,-.54,-6,(tip,-6))
    for j in range(3):
        p.box('e68348',2-.84*j,-2.4+3.1*j,6-.36*j,3.62,1.83,.93,'a34530')
        p.line('ffc77e',1.23,3-.8*j,-1.19+3.1*j,(5.7-j,-1.19+3.1*j))
    p.line('bd5a38',1.03,-3.7,-2.1,(-1,-4,4,-2.7,1.63,.7))
    p.end()
    p.ctx.restore()


def _power(i,extra):
    # Two attempts to light the wick before the repair, then a steady glow.
    light=curve(i,0,0,10,.76,16,.34,21,.58,29,.09,36,.47,45,0,69,.1,78,.02,
                 89,.34,94,.03,101,.51,109,.13,117,.02,124,.56,128,1,136,.72,
                 150,1,167,.84,179,1,194,.83,207,1,221,.81,237,1)
    return max(light,extra*curve(i,118,0,124,1,139,1,154,0))


def _bug(i,extra,x,y,size,light):
    def c(*v):return curve(i,*v)
    roll=c(0,23,11,-13,22,8,31,22,39,-14,48,-6,52,0,
           177,0,185,13,198,-16,210,9,220,-5,239,23)
    squash=c(48,0,52,.11,55,.27,60,-.07,65,0,98,0,100,.09,104,0,
             128,0,133,-.09,138,0,171,.14,179,-.09,185,0)
    wing=c(0,1,38,.87,49,.35,57,.05,68,.22,78,.04,124,.03,130,.96,139,.4,
           147,.15,166,.27,177,1,244,1)+extra*c(131,0,145,.53,168,0)
    p.move(x,y+7.25*size,roll,size*(1+.39*squash),size*(1-squash))
    p.move(0,-7.25)
    for d in (-1,1):
        flap=sin(i*.93+.6*d)
        p.move(d*4.38,.31,-d*(3+wing*(35+21*flap)),d*(.89+.24*wing),.7+.34*wing)
        p.path('bf79deda',[0,0,(1,-4,9,-7,10,-3),(12,1,6,4,0,1)],1.16)
        p.line('edfff7',1.57,2,-1.1,(5,-3,8,-2.84))
        p.oval('d1defbff',4.9,1.5,3.05,1.58,.88)
        p.end()
        tip=6.4*d+.79*sin(i*.37+d)
        p.line(p.INK,1.28,3*d,-4.2,(4*d,-10,tip,-11))
        p.oval('ffdc5d',tip,-11,1.56,1.56,1.09)
    p.oval('945347',0,1.2,6.73,6.19,1.4)
    p.oval('a4bcab',0,.65,6,5.43)
    p.oval('d4e6c8',-.37,-.18,5.79,4.54)
    if light:
        p.ctx.saveLayerAlpha(None,round(255*light))
        p.oval('ffb11f',0,1.12,6.11,5.62)
        p.oval('fff665',-.18,.64,5.91,5.08)
        p.oval('fffec8',-.6,.27,5.26,4.25)
        p.ctx.restore()
    p.line('ffffff',1.1,-4.83,.58,(-4.69,1.95))
    for d in (-1,1):
        shut=max(cards._arc(i,54),cards._arc(i,99),cards._arc(i,127),
                 cards._arc(i,149) if d<0 else 0,cards._arc(i,178))
        if shut<.78:
            p.oval(p.INK,2.44*d-.19,1.29,1.07,1.71*(1-shut))
        else:
            p.line(p.INK,1.03,d*2.44-1.3,1.3,(d*2.44,-.14,d*2.44+1.23,1.31))
    p.line('903b35',1.13,-1.28,3.42,(0,3.2+2.39*light,1.26,3.41))
    # The little helmet is a separate rigid shade; only its brim is touched.
    p.move(0,-2.45,_tilt(i))
    p.path('f19911',[-6.65,0,(-6.47,-8.36,6.49,-8.72,6.65,0)],1.46)
    p.poly('ffc526',-5.22,-1,(-4.45,-6.82,4,-6.8,5,-1))
    p.oval('ffc23e',0,-6.32,1.82,1.5,1)
    p.box('f69a29',-9,-1.56,18,3.13,1.48,1.29)
    p.line('fff190',1.14,-7.31,-.52,(7.37,-.52))
    p.box('fffce4',-4.36,-3.85,1.91,1.82)
    p.end()
    p.end()
    p.end()


def _spark(x,y,k):
    if k<.05:return
    p.move(x,y,0,k,k)
    p.poly('ffbc23',0,-5.1,(1.39,-1.53),(4.55,.04),(1.31,1.4),
           (0,5),(-1.42,1.28),(-4.57,0),(-1.4,-1.48),sw=1.08,edge='854443')
    p.oval('fffdd2',0,0,1.57,1.8)
    p.end()


def _light(i,s,b,x,y,size,light,extra):
    k=size*light
    if k:
        for radius,alpha in ((18,43),(14,63),(10,96)):
            p.oval('%02xffdb46'%round(alpha*k),x,y,radius*size)
    flash=curve(i,121,0,129,1,145,0)
    if flash:
        for j in range(7 if extra else 4):
            a=radians(-161+j*(29 if extra else 52))
            r=13+5*ease((i-124)/15)
            p.move(x+r*cos(a),y+r*sin(a),a*180/pi,flash,flash)
            p.line('df7434',3.07,-1,0,(3.61,0))
            p.line('fff9a1',1.84,-1,-.27,(3.61,-.27))
            p.end()
    for j,(at,dx,dy) in enumerate(((99,-9,-11),(103,-15,-4),(129,9,-13),(137,-8,-17),
                                    (153,15,-7),(160,-10,-10),(181,2,11),(197,11,7))):
        _spark(x+dx,y+dy-.31*(i-at),(.71+.22*(j%2))*curve(i,at-5,0,at,1,at+8,0))
    gleam=curve(i,128,0,137,1,144,.32,148,0,153,.68,160,0)
    if gleam:
        p.move(*b['head'][0],s['pitch'])
        for dx,dy in ((-3.4,5.2),(15.1,3.2)):
            _spark(dx,dy,.53*gleam)
        p.end()


def _petals(i,x,y,b,front):
    # The five points of her enamel pin scatter into a halo, spiral round
    # the braid and rejoin the repaired lamp on its last sweep over the hat.
    def c(*v):return curve(i,*v)
    hx,hy=b['head'][0]
    cx=c(126,68,145,46,157,42,182,hx-23,197,hx-21,212,20)
    cy=c(126,54,147,22,158,20,184,hy+22,197,hy+22,212,29)
    rx=c(126,7,146,49,157,45,174,29,189,18,201,19,217,10)
    ry=c(126,6,146,41,157,43,174,34,189,13,201,18,217,10)
    for j in range(5):
        # Change depth only while the petal clears the silhouette. Three
        # lights go behind her face and emerge beside the left plait.
        if front!=(i>=(0,0,191,147,153)[j]):continue
        f=ease((i-125-j*1.25)/19)*(1-ease((i-198-j*.85)/17))
        if not f:continue
        a=2*pi*j/5+c(125,0,145,-.93,161,-1.98,181,-3.69,205,-6.25,219,-7.1)
        dx,dy=rx*cos(a),ry*sin(a)
        u=mix(x,cx+dx,f)-c(197,0,205,9.47,215,0)
        v=mix(y,cy+dy,f)
        k=(1+.14*cos(a))*min(1,f*2.5)*c(125,.5,142,1,163,.91,191,.69,213,.76)
        if 142<i<204:
            _spark(u-10.25*k*sin(a),v+10.25*k*cos(a),
                   .43*k*ease((i-142)/6)*ease((204-i)/9))
        p.move(u,v,a*180/pi+92,.92*k,1.17*k)
        p.oval('44ffe761',0,0,8.42,8.42)
        p.path('f19911',[0,6,(-2,3,-7,-1,-4,-5),(-3,-7,-1,-6,0,-4),
               (2,-7,5,-6,5,-3),(5,1,2,3,0,6)],1.33)
        p.poly('ffc526',0,4,(-4,-.22,-6,-6,0,-3),(5,-7,5,-1,0,4))
        p.oval('ffbd3a',0,-.03,2.51,2.9)
        p.oval('fffaa5',-.21,-.45,1.92,2.34)
        p.box('ffffff',-1.62,-2.91,2.19,1.74)
        p.end()


def layers(i,boost):
    assert 0<=i<LENGTH
    extra=bool(boost and i>BRANCH)
    s,b=_pose(i,extra)
    x,y=_flight(i,extra)
    size=curve(i,0,0,9,.77,18,.86,34,1,211,1,229,.71,244,0)
    light=_power(i,extra)
    out={}
    def add(name,z,draw,top=0,centre=40,width=150):
        def paint():
            p.move(-centre,0)
            draw()
            p.end()
        _add(out,name,centre,z,paint,top=top,width=width)
    add('prop_xiaomanShadow',1,lambda:carry._shadow(s,b))
    add('xiaoman',3,lambda:_worker(s,b))
    if s['palm']:add('xiaoman_palm',4,lambda:_palm(s,b),centre=71,width=82)
    if size:
        add('fx_glow',5,lambda:_light(i,s,b,x,y,size,light,extra),top=min(0,floor(y)-28))
        add('prop_firefly',6,lambda:_bug(i,extra,x,y,size,light),
            top=min(0,floor(y)-21),centre=floor(x),width=48)
    if s['finger']:add('xiaoman_finger',7,lambda:_finger(s,b),centre=39,width=84)
    if extra and 125<i<219:
        if i<191:add('fx_halo',2,lambda:_petals(i,x,y,b,False),top=-40)
        add('fx_petals',8,lambda:_petals(i,x,y,b,True),top=-40)
    return out
