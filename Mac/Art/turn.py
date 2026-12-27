"""Turn through a frontal pose in 34 intervals. All coordinates are stage points."""
from math import sin, cos, radians, pi, hypot
from performance import curve, ease, mix


def _tint(a,b,t):
    return ''.join('%02x'%round(mix(int(a[i:i+2],16),int(b[i:i+2],16),t)) for i in (0,2,4))


def _at(q):
    """Bézier controls on the forward plane, then on the three-quarter plane."""
    def coords(front,side):
        return tuple(mix(a,b,q) for a,b in zip(front,side))
    return coords


def _cap(p,q,drop):
    c=_at(q)
    p.move(-q,-.48+drop,2.35*q)
    # The rim under the bill rolls away before the dome. The centre rib
    # turns from an arch in profile into a vertical band on the front.
    p.path('312138',[*c((-32,1),(-29,10)),c((-24,-15,24,-15,32,1),(-18,-12,28,-18,32,-7)),
           c((33,5,31,7,29,6),(35,-1,32,0,29,0)),c((23,-1,14,-6,0,-6),(28,-6,22,-8,9,-6)),
           c((-14,-6,-23,-1,-29,6),(-8,-2,-20,9,-27,15)),c((-31,7,-33,5,-32,1),(-30,16,-31,13,-29,10))],1.8)
    p.path('f19911',[*c((-28,1),(-28,9)),c((-28,-15,-18,-23,0,-23),(-31,-6,-20,-21,-7,-22)),
           c((18,-23,28,-15,28,1),(8,-29,22,-19,25,-10)),c((26,2),(25,-7)),c((0,-4),(-5,-4))],2.05)
    p.poly('ffc526',*c((-26,-2),(-26,2)),c((-25,-17,-14,-22,0,-22),(-26,-10,-14,-22,-4,-21)),
           c((14,-22,25,-17,26,-2),(11,-24,19,-17,21,-12)),c((0,-5),(-12,-3)))
    p.poly('ffe870',*c((-24,-8),(-26,-3)),c((-20,-20,-5,-23,0,-22),(-21,-18,-7,-22,-1,-21)),
           c((0,-20),(-5,-19)),c((-8,-20,-19,-16),(-18,-15,-23,-6)))
    p.poly('ffef99',*c((-21,-12),(-19,-12)),c((-16,-22,2,-24,18,-16),(-11,-22,0,-23,11,-21)),
           c((14,-15),(8,-19)),c((2,-22,-11,-19),(-4,-22,-14,-14)))
    p.path('d77611',[*c((-6,-24),(-15,-19)),c((-4,-26,4,-26,6,-24),(-12,-25,-4,-27,3,-25)),
           c((7,-21,7,-16,7,-11),(9,-24,14,-17,15,-11)),c((-7,-11),(5,-9)),
           c((-7,-16,-7,-21,-6,-24),(-1,-19,-7,-21,-15,-19))],1.45)
    p.path('ffc328',[*c((-4,-23),(-13,-20)),c((-2,-25,2,-25,4,-23),(-8,-25,-1,-25,3,-24)),
           c((5,-20,5,-16,5,-11),(8,-23,12,-16,13,-12)),c((-5,-11),(7,-11)),
           c((-5,-16,-5,-20,-4,-23),(3,-18,-5,-23,-13,-20))])
    p.poly('fff195',*c((-4,-23),(-11,-22)),c((-1,-25,2,-24,4,-23),(-3,-26,1,-21,5,-20)),
           c((4,-21),(8,-15)),c((-2,-22),(6,-15)),c((-3,-18,-4,-15),(-1,-23,-7,-22)))
    # The glint travels across the curved shell, leaving the outer width intact.
    p.move((1-q)*11.6, -1.9*(1-q))
    p.poly('ffe993',-14,-11,(-14,-15,-10,-17,-9,-14),(-9,-12),(-11,-13))
    p.box('fffbe0',-13,-14,2,2)
    p.end()
    for sign,opacity in ((1,1),(-1,1-q)):
        if opacity>0:
            p.move(0,-4*(1-q),0,sign,1)
            p.line('d77713',opacity,-19,-4,(-18,-2))
            p.line('e58a10',1.1*opacity,-17,-6,(-15,-3))
            p.end()
    p.path('e88709',[*c((-32,1),(-30,10)),c((-26,-8,-13,-11,0,-11),(-22,0,-9,-8,7,-11)),
           c((13,-11,26,-8,32,1),(21,-14,28,-13,32,-8)),c((33,3,32,6,30,5),(35,-5,33,-2,31,-1)),
           c((24,-2,12,-6,0,-6),(28,-7,21,-8,9,-6)),c((-12,-6,-24,-2,-30,5),(-9,-3,-22,7,-28,14)),
           c((-32,6,-33,3,-32,1),(-30,14,-31,12,-30,10))],1.82)
    p.path('ffbc1d',[*c((-31,1),(-29,10)),c((-23,-7,-10,-10,0,-10),(-16,-4,2,-9,16,-11)),
           c((10,-10,23,-7,31,1),(26,-12,29,-10,31,-7)),c((23,-4,12,-7,0,-7),(26,-9,19,-10,6,-7)),
           c((-12,-7,-23,-4,-31,1),(-12,-3,-21,5,-29,12))])
    p.line('fff59e',1.48,*c((-25,-4),(-26,7)),c((-10,-12,10,-12,25,-4),(-8,-8,15,-14,25,-10)))
    p.line('fffadd',1.3,*c((-6,-9),(-8,-3)),c((6,-9),(4,-7)))
    p.end()


def _head(p,x,y,yaw,roll,drop,eye,look,blink,brow):
    # Each temple and ear is foreshortened independently. Eye spacing remains
    # binocular, and gaze is defined in screen coordinates before the head turns.
    side = 1 if yaw>=0 else -1
    q=abs(yaw)
    c=_at(q)
    p.move(x,y,roll,side,1)
    p.path('de7047',[*c((-24,2),(-23,9)),c((-24,-12,-16,-18,0,-18),(-27,-4,-19,-18,1,-18)),
           c((16,-18,24,-12,24,2),(17,-18,23,-12,25,-.8)),c((26,6,26,11,25,15),(30,1,34,6,34,14)),
           c((24,22,19,25,11,25),(34,21,29,23,22,24)),c((4,26,-4,26,-11,25),(12,26,-6,25,-11,24)),
           c((-19,25,-24,22,-25,15),(-17,23,-20,20,-21,17)),c((-26,11,-26,6,-24,2),(-26,17,-29,11,-23,9))],2.05)
    p.poly(p.SKIN,*c((-23,2),(-19,11)),c((-23,-7,-9,-12,0,-12),(-19,-2,-12,-12,8,-12)),
           c((9,-12,23,-7,23,2),(22,-12,23,-5,24,.5)),c((26,9,25,16,22,19),(29,2,32.7,6,32.8,13)),
           c((19,23,8,24,0,24),(33,19,28,21,22,22)),c((-13,24,-26,23,-23,2),(8,24,-11,24,-15,20)))
    p.poly('ffbf7d',*c((-19,10),(-6,7)),c((-8,5,12,5,19,10),(9,6,30,1,31,10)),
           c((20,14,17,17,14,19),(32,15,31,18,29,19)),c((9,17,4,17,0,18),(25,17,21,16,9,18)),
           c((-6,17,-20,20,-19,10),(1,20,-6,17,-6,7)))
    p.poly('ec8349',*c((-23,-3),(-17,0)),c((-12,-11,11,-11,23,-3),(-10,-13,7,-11,17,-11)),
           c((23,-1),(19,-10)),c((7,-7,-7,-7,-23,-1),(4,-9,-11,-2,-17,3)))
    for j,(u,v) in enumerate([(-8,20),(-7,17),(-3,21),(1,18),(4,21),(8,19),(13,21),(18,18),(22,20),(26,17),(29,15),(23,15)]):
        a,h=[(-19,16),(-16,19),(-12,21),(-9,17),(-5,20),(-2,18),(2,18),(5,20),(9,17),(12,21),(16,19),(19,16)][j]
        p.box('ed9357',mix(a-.68,u,q),mix(h,v,q),1.36,1.27)
    for d in (-1,1):
        visible = 1 if d==1 else 1-ease(q/.82)
        if visible<.01:continue
        # On the far side the ear first appears at the outer silhouette.
        # Its inside contour opens only after the sideburn comes into view.
        offset = -4.9*(1-q) if d==1 else 4.9+10.9*q
        p.move(offset,-1.3*(1-q),0,d,1)
        p.move(-18.55,5,0,.38+.62*visible,1)
        p.move(18.55,-5)
        p.ctx.save()
        if d==1:
            p.path('292642',[-23,11,(-26,0,-24,-8,-13,-14),(-3,-13),(-17,-6,-13,4,-11,9),(-15,10),(-20,11)],1.54)
        else:
            p.ctx.clipRect(p.sk.Rect.MakeLTRB(-24,-5,0,20))
            p.path('292642',[-23,11*visible,(-26,0,-24,-8,-13,-14),(-3,-13),(-17,-6,-13,4,-11,9*visible),(-15,10*visible),(-20,11*visible)],1.54*visible)
        p.poly('403651',-23,3,(-21,-6,-14,-7,-12,-8),(-17,-5,-20,-3,-19,2))
        p.ctx.restore()
        p.move(-18-2*q,11 if d==1 else 5+6*visible,0,1 if d==1 else .2+.8*visible,visible)
        p.path(p.SKIN,[2,5,(-8,8,-10,-5,-3,-6),(.3,-7,3,-4,4,-1),(4,3)],1.8)
        p.oval(p.SKIN,3,2,2.8,3.1)
        p.poly('d86d3a',-4,1,(-5,-5,1,-4,1,1.9),(-2,3))
        p.line('ffcb83',1.1,-5,-2,(-4,-4,-2,-4))
        p.end()
        p.end()
        p.end()
        p.end()
    p.move(0,.98)
    for f in (1,0):
        u,v=c((10.55 if f else -10.55,.2),(18.55,-.94) if f else (.25,.38))
        w=mix(.955,.8 if f else 1,q)
        p.move(u,v,0,w/(.8 if f else 1),1)
        p.eye(0,0,f,blink,look,brow*(1-.54*q*f),(side*eye-4.25+1.03*look)/.64)
        p.end()
    p.oval('f08249',11.98*q,4.45,3.83,2.36)
    p.oval('ff9e5b',12*q,3.7,3.36,2.26)
    p.oval('ffd291',11.6*q,3.2,1.35,.78)
    for d in [1,-1]:
        visible=1 if d==1 else 1-ease(q/.76)
        if visible<=0:continue
        for j in (0,1,2):
            u=mix(-19,-10,q)+j*2.5
            p.line('f4794d',1.42*visible,d*u,7,(d*(u+1.8),8.55))
    p.move(14*q,12.3+.52*brow,1.7*brow)
    p.line(p.INK,1.54,*c((-8.5,1.1),(-8,2)),c((-4,-1.9,4,-1.9,8.5,1.1),(-3,-1,5,-2.5,9,-1.4)))
    p.line('ffc689',1,-4,2+q,(4,2-q))
    p.end()
    p.end()
    _cap(p,q,drop)
    p.end()


def _body(p,x,y,roll,yaw):
    p.move(x,y,roll)
    p.path('e6bc8d',[-20,-2,(-25,-15,-21,-27,-12,-29),(12,-29),(19,-28,24,-10,20,-2),(5,4,-9,5,-20,-2)],2.14)
    p.poly('ffedc3',-20,-9,(-23,-21,-17,-28,-12,-27),(12,-27),(20,-20,19,-14,19,-11))
    p.path('222757',[-22,-12,(-11,-9,10,-15,21,-13),(23,-6,22,.5,18,3),(4,9,-14,7,-22,2)],1.83)
    p.poly('394987',-21,-10,(-6,-8,11,-12,20,-11),(22,-5,19,2,14,2),(-1,5,-20,4,-21,-1))
    p.move(.91*sin(yaw*pi),0,0,1-.094*(1-yaw*yaw),1)
    for d in (-1,1):
        p.path('242951',[d*16,-28,(d*9.5,-29),(d*9,-16),(d*12,-12),(d*15,-16)],1.53)
        p.line('47528b',1.85,d*12,-26,(d*12,-19))
    p.path('364581',[-15,-16,(0,-15,15,-17),(19,-6,19,1,12,3),(-2,4,-14,4,-16,.2)],1.27,'25264e')
    p.path('3e4e8e',[-6,-10,(8,-10),(8,-3,6,-1,2,-1),(-4,-1,-6,-4,-6,-10)],1.17,'283467')
    p.line('5367ab',1.13,-4.8,-8.65,(6,-8.9))
    for d in (-1,1):
        p.box('efe1cd',d*12-3.9,-19,7.8,7.52,1.25,1.64)
        p.box('22192f',d*12-1.72,-17.1,3.5,3.7,.5)
        p.box('fff6d4',d*12-3.1,-18.25,3.2,1)
    p.end()
    for d in (-1,1):
        view=ease((1-d*yaw)/1.39)
        if view<=0: continue
        p.move(d*(20-4*view),-.55,-d*10,view,1)
        p.path('b46524',[-6,-4,(6,-4),(5,8),(-5,8)],1.68)
        p.box('e79529',-4.5,-2.5,8.5,8.63,1)
        p.path('ffc553',[-5,-4,(5,-4),(4,0),(-.5,2,-5,0)],1.17,'663327')
        p.box('654030',-1.67,-.25,3.35,3.32,.5,.83)
        p.box('ffd682',-.86,0,1.7,1.36)
        p.end()
    p.end()


def _leg(p,hip,knee,ankle,angle,toe,near):
    shadow=_tint('232549','242d60',near)
    denim=_tint('2f3668','37488a',near)
    u,v=knee
    for color,w in [(p.INK,20.2),(shadow,17.1)]:
        p.line(color,w-2,hip[0],hip[1]+.98,knee)
        p.line(color,w-3,u,v,(ankle[0],ankle[1]-5.1))
    p.line(denim,14.56,hip[0]+toe,hip[1]-.22,(u+toe,v-.8))
    p.line(denim,11.75,u+toe,v-.3,(ankle[0]+toe,ankle[1]-4.1))
    p.line(_tint('364279','465da0',near),2.4,u+toe,v-5,(u+5*toe,v-4,u+6*toe,v-.5))
    p.line(shadow,1.65,u-6*toe,v-2,(u-2*toe,v-1.5))
    q=abs(toe)
    c=_at(q)
    side=1 if toe>=0 else -1
    p.move(*ankle,angle,side,1)
    p.path('562c34',[*c((-7,-6),(-9,-6)),c((7,-6),(4,-7)),c((8,-3),(4,-3)),
           c((10,-1,11,2,10,5.3),(11,-3,15,0,14,5.3)),c((-10,5.3),(-9,5.3)),
           c((-11,2,-10,-1,-7,-6),(-10,1,-10,-3,-9,-6))],1.95)
    p.poly(_tint('6c3536','854433',near),*c((-6,-4),(-7,-4)),c((6,-4),(2,-4)),c((7,-2),(3,-2)),
           c((8,0,9,2,8,3.4),(10,-2,13,.4,12,3.4)),c((-8,3.4),(-6,3.4)))
    p.poly(_tint('874835','ac6140',near),*c((-6,2),(4,2)),c((-3,-1,3,-1,6,2),(5,-1,10,-2,11,2)))
    p.box(_tint('a2694e','d98d56',near),9.2*q-1.2,.23,2.4,1)
    p.box('251931',-10+q,3.04,20+q*3,2.42,.35)
    p.box('49293a',-3.5-4.06*q,3.73,7,.82)
    p.end()
    p.move(*ankle,p.link(knee,ankle)*.23+angle*.71,side,1)
    p.path(shadow,[-8-q,-6,(8-q,-6),(8,-1.75),(-2*q,-.2,-8-q,-2)],1.3)
    p.line(denim,1.5,-6-q,-4.61,(6-q,-3.95))
    p.end()



def _arm(p,a,j,w,depth,yaw):
    # Local +X points toward the chest. Light, cuff and thumb depend on the
    # depth of this arm, independently of the other arm's drawing order.
    skin=_tint('df854b',p.SKIN,depth)
    hi=_tint('f49d5f','ffca82',depth)
    length=hypot(w[0]-j[0],w[1]-j[1])
    p.move(*j,p.link(j,w))
    p.oval(p.INK,0,1,8.72,8.5)
    p.path(skin,[-7.5,.15,(-8,length*.43,-6.3,length-1,-5.5,length+2),
           (5.6,length+1),(8.4,length*.18,7,.62),(6,-9,-5,-9,-7.5,.15)],1.8)
    p.line(hi,2.5,4.7,.1,(5.66,length*.3,4.23,length-.65))
    p.line('e8874a',1.68,-5.81,.13,(-6.9,length*.4,-4.46,length*.72,-4.35,length-.4))
    p.line('dc763f',.89,2.12,1.1,(4,1.9,3.4,5.2))
    p.end()
    u=hypot(j[0]-a[0],j[1]-a[1])
    p.move(*a,p.link(a,j))
    p.path('d19869',[-11.13,u-2,(-13,.1,-11,-10,.56,-10),(11,-10,12,.8,10.23,u-2),
                     (3,u-6,-5,u-5,-11.13,u-2)],1.89)
    p.poly(_tint('f4d6aa','fff0ce',depth),-9,u-5,(-12,-3,-6,-9,1,-9),
           (9,-8,10,-2,9,u-4),(4,u-10,-5,u-7,-9,u-5))
    p.poly(_tint('ffe4bc','fff9dd',depth),1,-8,(5,-7,9,-4,8,u-6),(5,u-8),(6,-3,4,-6,1,-8))
    p.path('deb58b',[-11,u-4,(-7,u-10,6,u-11,10.2,u-4),(11,u+.62),
                     (5,u-4,-6,u-4,-10.1,u+.62)],1.65)
    p.poly('ffefcd',-9,u-4,(-4,u-10,7,u-8,9,u-4),(9,u-2),(1,u-6,-6,u-4,-9,u-2))
    p.end()
    q=abs(yaw)
    direction=1 if yaw>=0 else -1
    c=_at(q)
    p.move(*w,-9*yaw,direction,1)
    p.path(skin,[*c((-6,-4),(-6.1,-3)),c((-8,0,-7,7,-4,8),(-8.1,2,-6.64,6.5,-4.22,7.85)),
           c((-3,8.7,-1,8.7,0,8),(-2,9,0,8.45,1,7.85)),c((1,8.7,3,8.7,4,8),(3.22,8.31,5,7.33,5.23,6)),
           c((7,7,8,0,6,-4),(7.5,5.45,7.5,2.42,7.22,.63)),c((5,-8,-5,-8,-6,-4),(7,-6.58,1.1,-8.8,-3.6,-7))],1.71)
    p.poly(skin,-5.88,-4.5,(-5.15,-7.65,3.93,-7.5,5.13,-3.73),(5.63,2),(-5.68,2))
    p.move(-3.1*(1-q),0)
    p.poly(hi,-.76,-4.1,(3,-5.76,6,-1.56,5.42,1.18),(3.72,.2,.89,.2,-.76,-4.1))
    p.end()
    for i in (0,1):
        u=-2.5+i*4.1+1.73*q
        p.line('c2603b',1.11,u,5.22,(u+1.33,6,u+1.23,7.48-i*.89*q))
    if q>.05:
        p.move(4.2*(q-1),.3*(1-q))
        p.path(skin,[3,-3,(10,-3,10,1.3,7.17,2.3),(5.54,2.92,4.39,1.15,3.31,.7)],1.17*q,'9f4535')
        p.line(p.INK,1.48*q,6.82,-2.48,(9.55,-1.66,9.82,1,7.45,2.18))
        p.line('ffdc97',1.02*q,5.44,-1.45,(7.31,-1.11))
        p.end()
    p.end()


def _stance(h,i):
    def c(*k): return curve(i,*k)
    headYaw=c(3,1,7,.88,11,.41,14,0,18,-.62,23,-1)
    shoulderYaw=c(6,1,12,.62,17,0,23,-.78,28,-1)
    pelvisYaw=c(7,1,14,.57,19,0,25,-.75,30,-1)
    # Two short pivots. At least one shoe stays flat for the entire turn.
    feet=[]
    for j,(start,end) in enumerate([(17,29),(6,17)]):
        t=max(0,min(1,(i-start)/(end-start)))
        angle=1-2*ease(t)
        raiseFoot=sin(t*pi)**2
        lift=(4.54 if j==0 else 3.9)*raiseFoot
        roll=(-9 if j==0 else 8)*raiseFoot
        x=mix(h[j][0],80-h[1-j][0],ease(t))
        y=mix(h[j][1],h[1-j][1],ease(t))-lift
        feet.append(((x,y),angle,roll,lift))
    shift=c(0,0,4,.31,10,-2.35,15,-1.7,22,2.43,25,2.21,31,-.42,34,0)
    drop=c(0,0,6,1.92,11,-.61,17,2.01,23,-.59,28,1.63,32,-.21,34,0)
    lean=c(0,0,5,-1,10,-3,15,.97,22,2.31,27,-1.61,34,0)
    hands=[]
    for j,d in enumerate((-1,1)):
        # The trailing fist crosses the apron a few frames after its shoulder.
        handTurn=c(6,1,12,.93,17,.46,22,-.49,28,-1)
        u,v=h[j+2]
        a,b=h[3-j]
        x=mix(u,80-a,(1-handTurn)/2)+.25*shift
        x+=c(0,0,5,1.05,12,4.88,18,2.18,25,-1.18,31,.57,34,0) if j==0 else c(0,0,7,-.7,13,.81,18,-2.91,23,-4.74,30,.66,34,0)
        y=mix(v,b,(1-handTurn)/2)+drop*.66
        y+=c(0,0,10,-1.17,15,-4.26,22,1,29,-.69,34,0) if j==0 else c(0,0,11,.83,18,-2.64,23,-4.19,28,-1.73,34,0)
        hands.append((x,y))
    return headYaw,shoulderYaw,pelvisYaw,feet,hands,shift,drop,lean


def _draw(p,home,i,state):
    def c(*k): return curve(i,*k)
    face,shoulders,hips,feet,hands,shift,drop,lean=state
    def joint(part,idx,d,yaw):
        u,v=home[1][('near' if d<0 else 'far')+part][idx][:2]
        a,b=home[1][('far' if d<0 else 'near')+part][idx][:2]
        return mix(u,80-a,(1-yaw)/2),mix(v,b,(1-yaw)/2)
    p.oval('36201831',40+hips+shift,97,30,3.6)
    for j,d in enumerate((-1,1)):
        (x,y),_,_,lift=feet[j]
        p.oval('58201831',x+hips,97.5-d*.5*hips,13-lift*.58,1.57)
    def draw_arm(j,front):
        d=2*j-1
        a,b=joint('Sleeve',0,d,shoulders)
        u,v=joint('Arm',0,d,shoulders)
        x,y=hands[j]
        # The fists stay on their anatomical sides as the nearer sleeve changes.
        sign=-d
        near=-d*shoulders
        depth=(near+1)/2
        cover=ease((near+.45)/.78)
        if front and cover==0 or not front and cover==1:
            return
        shoulder=(sign*(a+.76*shift+22*sin(radians(lean))+3.81*d*(1-shoulders**2)),b+drop+d*lean*.33)
        elbow=(sign*(u+shift*.28-d*(.42+.52*d*shoulders)*(1-shoulders**2)),v+.52*drop-.1*d*lean)
        hand=(sign*x,y)
        p.move(0,0,0,sign,1)
        if front and cover<1:
            # Carry the leading edge of the sleeve around the curved bib.
            edge=sign*(40+shift)-23
            mask=p.sk.Path()
            mask.moveTo(edge-48,35)
            mask.lineTo(edge+17*cover,35)
            mask.cubicTo(edge-1+15*cover,55,edge-3+19*cover,70,edge+4+20*cover,89)
            mask.lineTo(edge-48,89)
            mask.close()
            p.ctx.clipPath(mask)
        _arm(p,shoulder,elbow,hand,depth,near)
        p.end()
    for j in (0,1):
        draw_arm(j,False)
    for j,d in enumerate((-1,1)):
        ankle,toe,ang,lift=feet[j]
        x,y=joint('Thigh',0,d,hips)
        u,v=joint('Calf',0,d,hips)
        _leg(p,(x+shift,y+drop),(u+.66*shift+.37*d*drop,v-.48*lift),ankle,ang,toe,.5-.5*d*hips)
    _body(p,40+shift,73.91+drop,lean,shoulders)
    for j in (0,1):
        draw_arm(j,True)
    eye=c(0,4.25,2,2.94,6,-3.31,11,-3.37,17,-4.28,22,-4.62,30,-4.25)
    look=c(0,0,7,.18,14,.27,20,.135,28,.18,34,0)
    blink=c(5,0,8,.91,9,.88,12,0)
    brow=c(0,0,5,.53,9,.23,15,-.48,22,-.29,29,.17,34,0)
    x=c(0,43.1,4,43.02,9,41.62,14,39.72,20,37.16,24,37.58,29,36.97,34,36.9)
    y=c(0,30.17,6,32.47,12,29.44,17,31.85,24,29.55,29,31.16,34,30.17)
    roll=c(0,-3,6,-2.11,12,-4.06,17,1.31,22,3.76,26,2.05,30,3.31,34,3)
    cap=c(0,0,7,.79,12,-.35,19,.62,24,-.29,30,.52,34,0)
    _head(p,x,y,face,roll,cap,eye,look,blink,brow)


def frames(home,ink):
    keys=('nearBoot','farBoot','nearHand','farHand')
    home_xy=[home[1][name][0][:2] for name in keys]
    base=ink.frame(0,[home])[0]
    out=[]
    for i in range(35):
        state=_stance(home_xy,i)
        feet,hands=state[3:5]
        anchors=[[round(2*x,3),round(2*y,3)] for x,y in [feet[0][0],feet[1][0],*hands]]
        if i==0:
            img=base
        elif i==34:
            # Reflect the home key drawing about stage x=40 pt (tile column 104).
            img=base.copy()
            img.paste(base.crop((0,0,208,204)).transpose(0),(0,0))
            ink.compose_picture(img,[(base,(208-base.width,0),True)])
        else:
            img=ink.render(128,-12,lambda:_draw(ink,home,i,state))
        out.append((img,anchors))
    return out
