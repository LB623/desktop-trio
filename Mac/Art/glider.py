"""Lao Jiao folds a blueprint. World points at 60 Hz, Y positive down."""
from math import sin, cos, pi, radians, floor
import ink as p
import tap, cards, carry
from performance import curve, ease, mix

LENGTH=228
BRANCH=88
PEAK=153


def _pose(i,boost):
    c=lambda *k:curve(i,*k)
    loop=boost and i>BRANCH
    # Eyes lead the throw. The release is driven by hips and elbow, followed
    # by a small overshoot of the wrist. Both boot sockets stay at home.
    lean=c(0,0, 12,4.6, 22,1, 33,5.3, 42,2, 51,6.1, 60,.8, 68,-8.9, 79,10.6, 85,8, 93,1)
    dip=c(0,0, 11,2.1, 23,.36, 33,2.59, 40,.41, 51,2.32, 60,.38, 69,3.16, 79,-.2, 87,.62, 95,.12)
    pitch=c(0,-3, 10,6, 21,2, 34,9.4, 42,4.1, 51,9.2, 61,1.8, 69,5, 80,-6.7, 94,-12.35)
    gaze=c(0,0, 8,-6, 28,-6.3, 34,-8.1, 41,-4, 49,-5.9, 62,-2, 69,-5.4, 75,0, 91,-1.4)
    look=c(0,0, 9,.86, 18,.53, 34,.86, 51,.94, 63,.63, 74,.09, 85,-.5, 92,-.62)
    brow=c(0,0, 8,-.6, 37,-.45, 44,.06, 53,-.84, 64,-.23, 74,-.69, 81,.88, 92,.64)
    rim=c(0,0, 13,.5, 22,0, 35,.7, 44,-.3, 55,.5, 65,.17, 74,.9, 82,-.6, 90,.23)
    mouth=0
    if i>92:
        u=ease((i-92)/6)
        if loop:
            lean=mix(lean,c(92,1, 102,-5, 114,-10, 126,-5.9, 133,-3, 137,-1, 144,-6, 155,-3.4, 168,-10.8, 181,-7, 194,3),u)
            dip=mix(dip,c(92,.12, 110,.35, 123,1.34, 132,.22, 137,3.1, 143,.25, 155,.82, 169,6.34, 183,1.41, 194,1.87),u)
            pitch=mix(pitch,c(92,-12, 104,-16, 117,-10, 128,-12, 133,-9, 138,2.71, 145,-9, 153,-14.4, 160,-6, 169,12, 181,7, 194,4),u)
            look=mix(look,c(92,-.6, 109,-.67, 125,-.5, 139,-.43, 156,-.65, 171,-.17, 181,.04, 194,.81),u)
            gaze=mix(gaze,c(92,-1.4, 101,-4, 112,-13.5, 123,-12, 135,-7.9, 155,-7.9, 166,-13, 178,-12, 193,-7),u)
            mouth=c(97,0, 113,.73, 128,.45, 138,.06, 145,1, 156,.97, 167,.02, 173,.16, 185,0)
            brow=mix(brow,c(92,.64, 111,1.11, 132,.86, 137,-.91, 146,1.34, 156,1.31, 168,-.64, 183,-.81, 194,-.34),u)
            rim=mix(rim,c(92,.1, 115,.4, 130,0, 135,2.11, 140,-.83, 146,.46, 151,0, 171,.87, 177,-.58, 187,0),u)
        else:
            lean=mix(lean,c(92,1, 106,-3.7, 116,-2, 135,6.87, 142,9.1, 156,2, 170,3.1, 185,.43, 194,3),u)
            dip=mix(dip,c(92,.1, 104,.89, 117,.19, 135,.71, 142,3.31, 155,.4, 170,1.11, 183,.14, 194,1.87),u)
            pitch=mix(pitch,c(92,-12, 109,-16, 121,-9.6, 136,1.24, 142,7.27, 154,1.2, 167,-3.8, 177,1, 194,4),u)
            look=mix(look,c(92,-.62, 107,-.55, 121,-.4, 136,.53, 144,.8, 163,.21, 194,.81),u)
            gaze=mix(gaze,c(92,-1.4, 106,-3.51, 124,-1.1, 136,-1, 151,-1.83, 166,-.13, 194,-7),u)
            brow=mix(brow,c(92,.64, 112,1, 135,-.4, 141,-.87, 155,.6, 170,-.2, 194,-.34),u)
            rim=mix(rim,c(92,.1, 114,.42, 134,-.13, 144,.96, 152,-.48, 168,.11, 194,0),u)
    if i>194:
        lean=c(194,3, 201,5.42, 211,1.2, 220,-1.2, 227,0)
        dip=c(194,1.87, 202,2.43, 211,.23, 220,.78, 227,0)
        pitch=c(194,4, 203,8, 216,-5.6, 227,-3)
        look=c(194,.81, 203,.89, 213,0)
        gaze=c(194,-7, 203,-6, 214,0)
        brow=c(194,-.34, 203,-.65, 216,.47, 226,0)
        rim=c(194,0, 206,.71, 214,-.4, 221,0)
    lift=c(0,0, 27,.86, 57,.64, 67,.27, 81,2.67, 99,.38, 131,1.1, 152,1.34, 169,5.13 if loop else .83, 187,1, 216,0)
    s,b=tap._stance(carry.HOME,-.14*lean,dip,lean,lift,.71*lean,1.29*dip,pitch)
    blinks=(13,43,70,136,161,184,209) if loop else (13,43,70,112,142,171,209)
    s.update(look=look,alert=gaze,brow=brow,blink=max(cards._arc(i,k) for k in blinks),
             helmet=rim,surprise=mouth,smile=0 if loop else c(145,0, 160,.8, 177,.6, 195,0),
             cross=c(137,0, 145,1, 155,1, 161,0) if loop else 0)
    return s,b


def _roll(x,y,angle):
    a=radians(angle)
    return x*cos(a)-y*sin(a),x*sin(a)+y*cos(a)


def _plane(i,boost,s,b):
    c=lambda *k:curve(i,*k)
    # Local zero lies on the central fold. The two folds are separate beats.
    if i<=88:
        return (c(0,40, 12,42, 23,46, 34,43, 43,47, 53,46, 61,53, 69,43, 78,73, 88,86, 98,89),
                c(0,70, 12,68, 24,58, 34,61, 43,56, 51,61, 60,53, 69,59, 78,44, 88,16, 98,-12),
                c(0,3, 12,16, 22,-5, 33,6, 40,-5, 51,3, 61,-9, 69,-5, 78,-47, 88,-72, 96,-84))
    if 194<=i:
        return c(194,45, 202,43, 212,39),c(194,60, 203,66, 213,71),c(194,0, 203,-13, 212,6)
    if not boost:
        # Nose swings through the bank and flares to horizontal for a catch.
        return (c(78,73, 88,86, 95,89, 108,81, 116,80, 126,88, 132,86, 139,79, 147,71, 161,73, 176,66, 194,45),
                c(78,44, 88,16, 97,-5, 105,-12, 114,-3, 126,24, 136,51, 142,61, 155,56, 167,56, 180,58, 194,60),
                c(78,-47, 88,-72, 96,-99, 105,-177, 114,-233, 123,-271, 129,-287, 136,-346, 143,-351, 155,-370, 168,-364, 178,-372, 194,-360))
    if i<133:
        return (c(78,73, 88,86, 95,89, 101,84, 109,55, 118,13, 123,5, 129,17, 133,34, 138,49),
                c(78,44, 88,16, 98,-18, 104,-34, 112,-43, 120,-34, 127,-15, 133,1, 136,5),
                c(78,-47, 88,-72, 98,-101, 106,-149, 113,-183, 120,-217, 124,-270, 128,-318, 133,-359, 138,-365))
    # Let the keel bounce once on the moving hardhat, then follow the head.
    hx,hy=b['head'][0]
    dx,dy=_roll(-4,-32+s['helmet'],s['pitch'])
    u=ease((i-169)/25)
    return (mix(hx+dx+c(133,2, 137,6, 143,3, 153,2, 169,-4),45,u)-14*sin(pi*u),
            mix(hy+dy+c(133,0, 137,-6, 143,0, 147,-1.2, 151,0),60,u),
            mix(s['pitch']+c(133,9, 139,-14, 146,-4, 152,-7, 170,-2),0,u)+20*sin(pi*u))


def _arms(i,boost,s,b,plane):
    c=lambda *k:curve(i,*k)
    x,y,r=plane
    def grasp(wx,wy):
        dx,dy=_roll(wx,wy,r)
        return x+dx,y+dy
    near=grasp(-12,5)
    far=grasp(1,6)
    # One palm supports the paper. The other smooths down the two creases.
    left=c(0,0, 11,1, 51,1, 67,0, 149,0, 169,1, 211,1, 227,0) if boost else c(0,0, 11,1, 51,1, 67,0, 169,0, 187,1, 211,1, 227,0)
    right=c(0,0, 16,1, 78,1, 89,0, 176,0, 195,1, 208,1, 227,0) if boost else c(0,0, 16,1, 78,1, 89,0, 119,0, 136,1, 208,1, 227,0)
    for k,g,target in [('near',left,near),('far',right,far)]:
        ax,ay=b[k+'Sleeve'][0]
        wx,wy=b[k+'Hand'][0]
        if k=='near':
            wx+=c(0,0, 63,-4, 81,-8, 96,1, 124,3, 148,-4, 169,-7, 206,0)
            wy+=c(0,0, 66,-5, 83,-13, 96,-4, 118,-3, 139,-8, 150,-10, 168,-14, 213,0)
            tx=mix(wx,target[0],g)+c(20,0, 32,10, 38,-2, 49,6, 55,0)
            ty=mix(wy,target[1],g)-c(20,0, 32,6, 39,0, 48,3, 55,0)
            if boost:tx-=c(151,0, 161,11, 170,0)
            side=-1
        else:
            wx+=c(0,0, 76,4, 82,13, 91,13, 108,5, 130,11, 152,6, 173,2, 212,0)
            wy+=c(0,0, 75,-16, 82,-42, 91,-29, 112,-9, 130,-16, 149,-8, 177,-9, 217,0)
            tx=mix(wx,target[0]+c(0,12, 23,12, 33,9, 44,-3, 53,0, 177,0, 195,9, 211,5),g)
            ty=mix(wy,target[1],g)-c(32,0, 43,8, 50,0)
            side=1
            if not boost and 115<i<136:
                take=ease((i-115)/19)
                tx=mix(tx,77,take*(1-ease((i-131)/5)))
                ty=mix(ty,52,take*(1-ease((i-131)/5)))
        # Orient the elbow outboard until the wrist crosses the breast.
        ex,ey=b[k+'Arm'][0]
        active=ease(i/13)*(1-ease((i-210)/17))
        ex=mix(ex,mix(ax,tx,.48)+side*(9.7-2.6*ease((ty-52)/16)),active)
        ey=mix(ey,mix(ay,ty,.52)+c(0,1, 16,4, 44,6, 68,5, 82,6, 103,2, 148,4, 166,1, 184,4, 202,5, 223,0),active)
        a,d=b[k+'Arm'][0]
        h,j=b[k+'Hand'][0]
        tap._arm(s,b,k,ex-a,ey-d,tx-h,ty-j,0)
    return left,right


def _fold(i,plane):
    x,y,r=plane
    size=ease((i-7)/13)*(1-ease((i-199)/14))
    if not size:return
    p.move(x,y,r,size,size)
    cut=ease((i-21)/16)
    fold=ease((i-37)/16)
    if fold<1:
        p.ctx.saveLayerAlpha(None,round(255*(1-fold)))
        a=(mix(19,2,cut),-12)
        b=(19,-12*(1-cut))
        d=(19,12*(1-cut))
        e=(mix(19,-7,cut),12)
        p.poly('fdf2ce',-17,-12,a,b,d,e,(-17+7*fold,12),(-17,-12),sw=1.85)
        p.poly('268bc5',-15,-10,(a[0]-.4,-10),(17,b[1]+1),(17,d[1]-1),(e[0]+.4,10),(-15+7*fold,10))
        if fold<1:
            for j in range(-2,3):
                p.line('8cd8ff',.87,-14+7*fold,4*j,(16-(1+abs(j)*6)*cut,4*j))
            for j in range(-2,3):
                x=j*6+4*fold
                h=9-cut*max(0,6+j*1.4)
                p.line('8cd8ff',.87,x,-h,(x,h))
            p.line('fff9e8',1.56,-10,4,(-10,-2),(-5,-6),(0,-2),(0,4),(-10,4))
        if cut>0:
            p.poly('b6eaff',a[0],-12,b,(19-18*cut,-12+9*cut),sw=1.16)
            p.poly('51afe0',e[0],12,d,(19-24*cut,12-10*cut),sw=1.16)
        p.ctx.restore()
    if fold>0:
        p.ctx.saveLayerAlpha(None,round(255*fold))
        p.poly('a6e6ff',-17,-12,(19,0),(-7,4),(-17,-12),sw=1.72)
        p.poly('fffbe8',-14,-10,(14,-.7),(-8,1))
        p.poly('318ecd',-7,4,(19,0),(-8,12),sw=1.55)
        p.poly('86d7f3',-7,4,(19,0),(-14,10),(-7,4),sw=1.64)
        p.poly('f9fff4',-6,5,(13,1),(-11,8.6))
        p.line('458ac6',1.27,-9,-7,(-5,-2.2))
        p.ctx.restore()
    p.end()


def _worker(s,b):
    p.arm(b,s,'far')
    for k in ('far','near'):p.leg(b,s,k)
    p.body(b,s)
    p.arm(b,s,'near')
    p.face(b['head'][0],dict(s,pupil=False))
    p.move(*b['head'][0],s['pitch'])
    g=max(-4.53,min(4.53,4.25-1.03*s['look']+.64*s['alert']))
    for x,y,w,focus in ((.25,1.36,1,4.14),(18.55,.04,.8,-4.14)):
        p.move(x,y,0,w,1-.94*s['blink'])
        u=mix(g,focus,s['cross'])
        v=-.72+3.26*s['look']
        p.oval(p.INK,u,v,2.05,2.34)
        p.box('fffdec',u-.15,v-1.86,.9,.94)
        p.end()
    p.end()


def _fingers(s,b,k,g,openhand):
    if g<=0:return
    p.ctx.saveLayerAlpha(None,round(255*g))
    ex,ey=b[k+'Arm'][0]
    x,y=b[k+'Hand'][0]
    skin='df854b' if k=='far' else p.SKIN
    p.line(p.INK,14.7,ex,ey,(x,y))
    p.line(skin,11.8,ex,ey,(x,y))
    p.line('ffbd7e',2.74,ex+.3,ey-3,(x+.3,y-3))
    p.move(x,y,0,1 if k=='near' else -1,1)
    p.oval(skin,0,.23,7.56,6.49,1.64)
    for j in [1,0,-1]:
        p.move(.87+j*3.8,1,-6*j+openhand*j*18)
        h=6.7-.63*abs(j)+6*openhand
        p.box('cf6a43',-2.26,-h,4.52,h+1.76,2.12,1.24)
        p.box('ffb46e',-1.91,-h+.26,3.82,h,1.77)
        p.line('ffe4ad',1.4,-.52,-h+1.69,(.27,-h+1.87))
        p.end()
    p.oval('ffb46e',4,.4,4.8,3.27,1.18)
    p.line('ffda8c',1.21,5,-1,(7,-.34))
    p.end()
    p.ctx.restore()


def _trail(i,boost):
    if i<80 or i>136:return
    last=None
    for k in range(18,-1,-1):
        t=min(i-k,132)
        if t<78:continue
        x,y,r=_plane(t,boost,None,None)
        if last and 4<k<17 and k not in (10,11):
            f=min(1,(i-78)/8)*(1-ease((i-126)/10))*(1-k/20)
            if f>0:
                p.line('28779f',3.17*f,*last,(x,y))
                p.line('beffff',1.7*f,*last,(x,y))
        last=(x,y)
    if boost and i>104:
        for x,y,t in ((69,-23,106),(49,-34,111),(13,-16,120)):
            a=curve(i,t,0,t+4,1,t+13,0)
            if a:
                p.move(x,y,6,a,a)
                p.poly('ffce3b',0,-6,(2,-1),(5,0),(1.6,2),(0,6),(-2,1),(-5,0),(-1,-2),sw=1.36)
                p.end()


def layers(i,boost):
    assert 0<=i<LENGTH
    boost=bool(boost and i>BRANCH)
    s,b=_pose(i,boost)
    plane=_plane(i,boost,s,b)
    left,right=_arms(i,boost,s,b,plane)
    out={}
    def add(name,z,fn,top=0):
        def draw():
            p.move(0,-top)
            fn()
            p.end()
        img=p.render(135,-24,draw)
        rect=img.getbbox()
        if rect:
            l,t,r,h=rect
            assert 0<l and r<270 and 0<t and h<204,(name,i,rect,top)
            out[name]=(img.crop(rect),l*.5-24,t*.5+top,z)
    add('prop_laojiaoShadow',1,lambda:carry._shadow(s,b))
    add('laojiao',3,lambda:_worker(s,b))
    if 7<i<213:
        add('prop_glider',6,lambda:_fold(i,plane),min(0,floor(plane[1])-31))
    if 79<i<136:add('fx_trail',2,lambda:_trail(i,boost),-50)
    if 1<i<226:
        def fingers():
            _fingers(s,b,'far',max(right,curve(i,76,0, 81,1, 100,0)),curve(i,76,0, 83,1, 93,0))
            _fingers(s,b,'near',left,0)
        add('laojiao_hands',7,fingers)
    if boost and 136<i<160:
        def shock():
            a=curve(i,136,0, 143,1.17, 149,.93, 155,.87, 160,0)
            p.move(73,5,9,a,a)
            p.poly('ffd457',-2,-1,(-1,-14),(5,-13),(2,0),sw=1.54)
            p.poly('ff982a',6,2,(12,-7),(17,-3),(9,5),sw=1.61)
            p.box('fff8ad',.1,-11,2,5)
            p.end()
        add('fx_alarm',8,shock,-29)
    return out
