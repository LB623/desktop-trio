"""Portable battery and folding fan. Shared wrist rig at 60 Hz."""
from math import cos, sin, radians, pi
import receive, ambush, forge, pickup, ink as p
from performance import curve, mix, ease

TIMING={'cell':(222,90,128),'heat':(222,90,146)}
pulse=receive._pulse
head=receive._head


def _battery(i,boost):
    c=lambda *v:curve(i,*v)
    k=c(19,0,30,.82,38,1,184,1,194,.79,204,0)
    # Lift it from the toolbelt. Two impatient attempts to knock it back to life.
    x=c(19,40,29,39,41,48,50,44,60,49,66,38,76,50,81,38,90,45)
    y=c(19,70,30,78,43,58,51,64,59,62,67,57,75,67,82,55,90,61)
    a=c(19,12,28,9,42,-12,52,4,60,7,68,-11,76,9,82,-13,90,0)
    if i>90 and boost:
        x=c(90,45,97,48,110,44,116,39,122,42,128,39,134,43,143,46,154,44,167,51,182,44,198,40)
        y=c(90,61,99,67,113,61,119,56,125,62,131,57,140,67,149,62,159,59,168,63,177,60,193,76,204,70)
        a=c(90,0,103,8,112,-2,116,-7,121,4,127,-6,133,3,142,9,150,-3,161,-9,170,4,180,-4,193,8,204,0)
    elif i>90:
        x=c(90,45,102,48,113,47,123,54,130,38,135,43,147,44,155,49,170,46,186,43,198,40)
        y=c(90,61,102,67,113,64,123,72,130,53,136,64,146,59,156,64,175,76,182,74,193,78,204,70)
        a=c(90,0,100,8,112,4,124,14,130,-15,136,3,144,-5,156,7,173,16,182,12,193,11,204,0)
    return x,y,a,k


def _cell(who,i,boost):
    c=lambda *v:curve(i,*v)
    charge=boost and i>90
    flair={'dali':1,'laojiao':1.12,'aliu':.83,'xiaoman':.92}[who]
    lean=c(0,0,10,-4,27,9,42,-6,50,4,58,-1,68,-8,76,5,83,-7,90,1)
    dip=c(0,0,14,.32,28,5.48,41,-.33,49,2.27,63,.81,68,-.54,75,3.18,82,-.4,90,1.58)
    pitch=c(0,-3,13,4,27,12,42,0,53,7,61,2,68,-5,76,9,83,-7,90,4)
    if charge:
        lean=c(90,1,103,6,112,1,118,-9,123,-2,129,-10,135,-4,141,8,151,-3,165,5,178,-2,194,8,207,-3,215,1,221,0)
        dip=c(90,1.58,101,3.6,110,2,118,-1.1,125,.82,131,-.96,140,5.81,150,.26,164,1.4,178,.21,194,4.36,208,-.21,215,.31,221,0)
        pitch=c(90,4,99,9,109,3,118,-15,124,-8,130,-16,135,-6,141,11,151,-6,163,-1,177,-4,194,9,206,-5,215,-2,221,-3)
    elif i>90:
        lean=c(90,1,98,4,109,3,123,11,130,-12,136,3,144,-3,156,1,173,8,181,6,194,9,206,-3,216,1,221,0)
        dip=c(90,1.58,101,2.4,112,.39,123,5.87,130,-1.23,136,3.36,144,.38,156,2,173,5.9,181,4.9,194,6.4,207,-.13,215,.38,221,0)
        pitch=c(90,4,103,8,114,3,123,12,130,-13,137,8,144,-1,157,4,174,16,181,13,194,15,207,-5,215,-2,221,-3)
    lean*=flair
    x,y,a,k=_battery(i,boost)
    s,b=receive._base(lean,dip,pitch,c(0,0,28,.5,42,2.6,58,.72,76,1.5,90,.6,126,1.7,154,.58,191,.2,216,0))
    openeye=c(106,0,115,1,133,1,143,0) if charge else 0
    slump=c(156,0,174,1,198,.7,209,0) if not charge else 0
    s.update(look=c(0,0,8,.6,30,.87,45,.55,51,.7,68,.44,79,.66,88,.51,118,.88,132,.29,142,.71,161,.45,183,.88,203,.64,217,0)-.87*openeye,
             alert=c(0,0,12,-6.73,30,-7.71,45,-4.57,67,-6.89,77,-3.12,84,-7.76,95,-5.8,119,-5.8,140,-6.51,152,-3.2,168,-.52,182,-4.73,195,-6.5,218,0),
             brow=c(0,0,13,1,29,-.47,41,.86,59,-.12,69,-.86,92,.57,108,.49,126,-.52,136,.28,163,.81,184,.42,201,-.5,219,0)+openeye*1.72,
             blink=max(slump*.65,*(pulse(i,t) for t in ([20,39,68,84,109,140,178,197] if charge else [20,39,68,84,116,130,152,175,198]))),
             helmet=c(0,0,29,.81,40,-.99,47,1.32,57,0,67,-1.23,74,.83,83,-1.12,94,0,112,.38,130,-1.33,140,1.61,148,-.85,160,0,193,.78,206,-.56,215,0)-openeye*1.24,
             gasp=c(18,0,27,.34,44,.5,53,0,88,0,97,.54,109,.35,117,0)+openeye*.83+slump*.59,
             smile=c(136,0,155,1,174,.88,195,.12,210,0) if charge else 0,
             mouth=c(57,0,66,.89,78,.34,85,.88,91,0,110,0,125,.93,143,0) if not charge else c(57,0,66,.89,78,.34,85,.88,91,0),
             active=c(0,0,18,.7,28,1,185,1,202,.61,217,0),grasp=k,jolt=openeye)
    hands=[]
    for d,rest in [(-1,14.6),(1,67.4)]:
        u,v=ambush.glider._roll(22.65*d*k,4.3*k,a)
        r=c(3,0,19,1,203,1,217,0)
        hands.append((mix(rest,x+u+d*(1-k)*5.7,r),mix(75.66 if d<0 else 76.16,y+v,r),r*(a+24*d)))
    ambush.wrists(s,b,*hands)
    return s,b


def _heat(who,i,boost):
    c=lambda *v:curve(i,*v)
    chill=boost and i>90
    stroke=c(56,0,63,1,73,-1,85,1,90,.4)
    if i>90:
        stroke=c(90,.4,97,-1,110,1,120,-1,130,1,140,-1,151,1,164,-1,176,.1,185,0) if not chill else c(90,.4,102,-1.17,110,1.45,118,-1.4,126,1.13,137,.1,150,-.1,170,.1,180,0)
    stroke*={'dali':1,'laojiao':1.05,'aliu':.87,'xiaoman':.95}[who]
    freeze=c(113,0,128,1,158,1,172,.81,186,0) if chill else 0
    shiver=freeze*sin((i-139)*.92)
    flutter=c(55,0,66,1,150,1,172,.78,185,0)
    pull=c(0,0,23,.45,31,1,48,.2,60,0)
    fatigue=c(0,0,12,.75,28,1,39,.91,55,1,74,.67,95,.53,118,.34,132,0)
    lean=c(0,0,12,4,28,7,34,4,46,-8,57,1,68,-4,90,-1,125,-7,155,-3,176,5,198,7,209,-4,217,1,221,0)+3.8*stroke+1.28*shiver
    dip=c(0,0,13,1,22,3,33,5,45,-.32,53,1,64,2.3,90,1.3,147,1.7,176,1,199,4.7,210,-.13,216,.45,221,0)+.92*stroke+1.23*freeze+.62*shiver
    pitch=c(0,-3,12,1,25,8,32,11,45,-7,57,-4,67,2,91,-5,125,-10,158,-6,180,-2,198,10,209,-6,215,-2,221,-3)+stroke*3.31+6*freeze+1.03*shiver
    if chill:
        dip+=3.6*pulse(i,117,6,7)+2.1*pulse(i,177,4,7)
        pitch-=5*pulse(i,124,9,17)
    s,b=receive._base(lean,dip,pitch,.57*pull+1.13*flutter+1.01*freeze)
    s.update(active=c(3,0,22,.89,32,1,196,1,218,0),look=c(0,0,19,.73,35,.87,56,.1,72,.29,106,.04,139,-.19,171,.19,184,.67,198,.91,217,0),
             alert=c(0,0,17,-3.5,34,-6.71,51,-.21,76,-1.73,89,-.37,122,-1.21,148,-2.7,171,-.58,189,-1.77,198,-5.88,221,0)-4.27*freeze,
             brow=c(0,0,25,-.83,45,.96,61,.77,72,.18,90,.43,124,.61,151,.42,168,.97,197,-.34,220,0)-1.53*freeze,
             blink=max(*(pulse(i,t) for t in (16,38,64,86,112,151,177,199)),c(91,0,110,1,126,.93,134,0,158,0,171,.61,184,0) if chill else c(100,0,115,.97,151,.94,173,0)),
             helmet=c(0,0,30,.83,43,-.74,48,.72,59,-.21,74,0,122,-.32,175,0,195,.78,206,-.61,218,0)+.29*stroke+.57*shiver,
             gasp=fatigue*.91,mouth=freeze*(.71+.29*shiver),
             smile=c(53,0,83,.8,115,.91,148,1,180,.72,205,0)*(1-ease(freeze*2)),
             heat=fatigue,freeze=freeze,shiver=shiver,
             fan=c(22,0,31,.28,44,1,191,1,200,.31,206,0),
             open=c(42,0,56,1,175,1,189,0),
             fanangle=c(22,-68,35,-48,45,-7,56,3,94,-1,116,1,157,7,180,9,193,-41,203,-59)+16*stroke+11*freeze)
    f=flutter*(.99-.37*freeze)
    near=c(4,0,23,.43,43,.72,58,.33,81,.43,115,.81,152,.56,183,.48,200,.74,219,0)
    nx=14.6+near*12.4-4.21*stroke+4*freeze
    ny=75.66-7*near+2.1*stroke-10*freeze+.74*shiver
    fx=c(0,67.4,13,65,27,46,35,58,46,75,55,72,148,73,179,74,193,57,201,49,216,68,221,67.4)+f*2.1*stroke+1.25*shiver
    fy=c(0,76.16,12,72,28,76,45,60,53,68,176,69,193,72,198,76,207,71,221,76.16)+f*5.45*stroke+6*freeze
    ambush.wrists(s,b,(nx,ny,-36*near),(fx,fy,s['fanangle']*s['fan']))
    return s,b


def pose(key,who,i,boost):
    return (_cell if key=='cell' else _heat)(who,i,boost)


def _meter(i,boost):
    x,y,a,k=_battery(i,boost)
    if k<=0:return
    p.move(x,y,a,k,k)
    p.box('75849d',18.5,-5.6,7.6,11.2,1.7,1.8)
    p.box('edf7ff',20,-4.5,5,6.2,1.2)
    p.box('667792',-22,-11.4,44,23.6,3.5,2.2)
    p.box('f4f5df',-20.9,-10.15,41.9,19.6,2.7)
    p.box('1a1d37',-18.8,-8.54,37.6,16.68,1.41)
    p.line('ffffff',1.2,-19,-9.86,(-8,-9.86))
    for n in range(4):
        x=-17.25+8.92*n
        p.box('414764',x,-6.79,7.42,13.5,.91)
        p.box('303653',x,-5.14,7.42,11.9,.66)
        charge=ease((i-94-5*n)/6) if boost else 0
        if n==0 and charge<1:
            dim=curve(i,35,1,51,.56,62,1,85,.63,96,1,109,.48,130,1,145,.73,150,1,162,0)*(1-charge)
            p.ctx.saveLayerAlpha(None,round(255*dim))
            p.box('ed2944',x,-6.79,7.42,13.5,.85)
            p.box('ff7756',x,-6.68,7.42,6.82,.85)
            p.line('ffd396',1.2,x+1.8,-5.41,(x+5.6,-5.41))
            p.ctx.restore()
        if charge>0:
            p.box('00ae75',x,6.71-13.5*charge,7.42,13.5*charge,.91)
            p.box('67f966',x,6.71-13.5*charge,7.42,10.71*charge,.91)
            p.line('edff97',1.43,x+1.39,6.71-11.8*charge,(x+5.87,6.71-11.8*charge))
    p.end()


def _grip(s,b,cell):
    # The front knuckles close on the case. The rear part of each hand
    # remains on the character so grabbing it never leaves a detached fist.
    k=s['grasp'] if cell else s['fan']
    if k<=0:return
    p.ctx.saveLayerAlpha(None,round(255*ease(2*k)))
    for near in ((False,True) if cell else (False,)):
        a=s['nearWrist' if near else 'farWrist']
        p.move(*b['nearHand' if near else 'farHand'][0],a+(24 if near else -24) if cell else a,-1 if near else 1,1)
        x=-5.04 if cell else -6.36
        p.poly('cb5839',4,-4,(7,1,2.1,5.77,-2.4,5.77),(x,5.65,x,2.08),
               (x-1.8,1.28,x-.27,-.57),(x-1.89,-3,x+.28,-3.37),
               (x-1.12,-5.1,x+.86,-6.73,-.45,-6.39),(2,-6.2,4,-4),sw=1.36)
        p.poly('ffae63',3,-4,(3.7,.3,1,3,-2.66,3.33),(x+.23,3.6,x+.93,1.26),
               (x-.59,.3,x+.9,-1.2),(x-.61,-2.27,x+1.21,-3.5),
               (x+.14,-4.88,x+2.32,-6.5,-.12,-5.5),(2.1,-5.08,3,-4))
        p.line('9e463a',.93,x+.08,-3.22,(x+2.72,-3.13))
        p.line('9e463a',.93,x,-.18,(x+2.31,.01))
        p.line('ffe1a0',1.14,x+1.65,-4.78,(x+3.19,-5.77,-1,-5.12))
        p.end()
    p.ctx.restore()


def _arcs(i,s,b):
    for side in (-1,1):
        k=curve(i,100+3*side,0,113,1,127,.84,137,0)
        if k<=0:continue
        x,y=b['nearHand' if side<0 else 'farHand'][0]
        hx,hy=head(s,b,30*side+1.3,-12)
        a=sin(i*.98+side)*3
        path=[x,y-6,(x+side*(10+a),y-12),(x+side*7,y-17),
              (hx+(11-a)*side,hy+13),(hx+6*side,hy+13),(hx+11*side,hy)]
        p.line('4eb9d8',3.57*k,*path)
        p.line('effffd',1.79*k,*path)


def _charge(i,s,b):
    j=s['jolt']
    k=curve(i,112,0,122,1.16,128,.94,136,1,144,0)
    if k>0:
        x,y=head(s,b,3,-24+s['helmet'])
        p.move(x,y-14*k-2*j,-7+sin(i*.53)*4,k,k)
        p.poly('ffb429',-1,-15,(10,-15),(4,-4),(12,-4),(-5,16),(-2,4),(-11,4),sw=1.97)
        p.poly('fff576',0,-13,(7,-13),(1,-2),(7,-2),(-2,8),(0,1),(-8,1))
        p.line('ffffff',1.52,-1.32,-10.76,(-5.64,-1.51))
        p.end()
    for side in (-1,1):
        z=pulse(i,132+side*5,10,17)
        if z>0:
            x,y=head(s,b,side*(15+.66*(i-114)),-25-z*13)
            forge._glint(x,y,z)


def _sweat(i,s,b,start):
    t=(i-start)/28
    if not 0<t<1:return
    k=sin(pi*t)**.6
    x,y=head(s,b,-22-t*3,-1+21*t*t)
    p.move(x,y,-18-10*t,k,k)
    p.poly('54bef3',0,-7,(1,-2,5,.1,4,3),(2,7,-4,6,-4,1),(-3,-2,-1,-3,0,-7),sw=1.28)
    p.oval('e4fcff',-1.33,.66,.93,1.74)
    p.end()


def _fan(s,b):
    k=s['fan']
    if k<=0:return
    p.move(*b['farHand'][0],s['fanangle'],k,k)
    spread=radians(5+39*s['open'])
    def radial(j,r):
        a=spread*(j*.25-1)
        return r*sin(a),-r*cos(a)
    # A paper fan, alternating mountain and valley folds. The wooden sticks
    # continue all the way to the grip so they still read when it is folded.
    for n in range(9):
        p.line(p.INK,2.86,0,3,radial(n,28))
        p.line('ffbd60',1.2,0,3,radial(n,28))
    for n in range(8):
        p.poly('e23a40' if n%2==0 else 'fa7055',*radial(n,13),radial(n,28.6),radial(n+1,28.6),radial(n+1,13),sw=.36,edge='bf3a37')
        p.poly('f9d987' if n%2==0 else 'fff1b2',*radial(n,23),radial(n,25.7),radial(n+1,25.7),radial(n+1,23))
        p.line('ad343d',.72,*radial(n,13.1),radial(n,28))
    p.line(p.INK,1.54,*radial(0,13),*(radial(n,13) for n in range(1,9)))
    p.line(p.INK,1.83,*radial(0,13),*(radial(n,29) for n in range(9)),radial(8,13))
    for n in (0,8):
        p.line(p.INK,3.57,0,3.82,radial(n,29.6))
        p.line('ffb44c',1.77,0,3.82,radial(n,29.6))
    p.oval('fff198',0,3.71,1.7,1.7,1.1)
    p.end()


def _cheeks(s,b):
    k=s['heat']
    p.move(*b['head'][0],s['pitch'])
    for x in [-5.4,26.1]:
        p.oval('%02xff473c'%round(98*k),x,10.8,5.31,2.87)
        for dx in [-3,0,3]:
            p.line('%02xe53831'%round(165*k),1.13,x+dx-1,9.5,(x+dx+.46,11.6))
    p.end()


def _breeze(i,boost):
    for start in ((63,85,110) if boost else (63,85,110,130,151)):
        t=(i-start)/23
        if not 0<t<1:continue
        k=sin(t*pi)**.73
        # A gust curls up from the fan rim, then slips behind the hard hat.
        p.move(82-t*74,32-43*t-21*sin(t*pi),-45+71*t,k,k)
        for col,w in [('508eb8',3.37),('cffbff',1.77)]:
            p.line(col,w,11,1,(4,0,-12,3,-12,-3),(-12,-8,-5,-7,-7,-3))
            p.line(col,w,-4,6,(-1,7,4,6))
        p.end()


def _snow(i,s,b):
    f=s['freeze']
    if f>0:
        x,y=head(s,b,0,-24+s['helmet'])
        p.move(x,y,s['pitch'],f,.4+.6*f)
        p.poly('87d4ff',-22,12,(-20,4,-16,2,-12,2),(-11,-5,-4,-7,0,-6),
               (5,-9,10,-7,12,-4),(17,-4,21,-1,20,4),(25,6,24,10,21,10),
               (19,18),(16,10),(13,9),(11,13),(9,7),(3,5),(0,13),(-3,6),(-10,8),(-13,17),(-16,10),(-22,12),sw=1.7)
        p.poly('e8ffff',-20,9,(-18,4,-13,4,-11,4),(-10,-3,-4,-5,1,-4),
               (6,-8,10,-5,11,-2),(18,-2,20,1,18,5),(14,7,11,5,7,3),
               (1,1,-9,5,-14,7),(-20,9))
        p.line('ffffff',1.77,2,-3,(6,-5,9,-3))
        p.line('cfecff',1.5,-13,9,(-13,12))
        p.end()
    for n,(x,y) in enumerate([(73,22),(45,-21),(14,-13),(-1,15),(87,-9),(18,-28),(68,-25),(9,16)]):
        t=(i-(103+n*7))/35
        if not 0<t<1:continue
        k=sin(pi*t)**.61
        p.move(x+6*cos(t*4+n),y+21*t*t,-96*t, k,k)
        for j in range(3):
            p.move(0,0,60*j)
            p.line('589acd',2.95,0,-5,(0,5))
            p.end()
        for j in range(3):
            p.move(0,0,60*j)
            p.line('e9ffff',1.47,0,-5,(0,5))
            p.end()
        p.end()


def layers(key,who,i,boost,s,b,add,hold=False):
    boost=boost and i>90
    cell=key=='cell'
    if not hold:add('prop_'+who+'Shadow',1,lambda:forge._shadow(b))
    add(who,3,lambda:pickup.draw(p,b,s),-1)
    if hold:
        add(who+'_hand',8,lambda:_grip(s,b,cell))
        return
    if cell:
        if s['grasp']>0:add('prop_cell',7,lambda:_meter(i,boost))
        if boost and 96<i<155:
            add('fx_arc',2,lambda:_arcs(i,s,b),-12)
            add('fx_bolt',6,lambda:_charge(i,s,b),-59)
        if not boost and 151<i<179:add('fx_sweat',6,lambda:_sweat(i,s,b,151))
    else:
        if s['heat']>0:add('fx_blush',4,lambda:_cheeks(s,b))
        if s['fan']>0:add('prop_fan',7,lambda:_fan(s,b))
        for start in (8,39):
            if start<i<start+28:add('fx_sweat',6,lambda:_sweat(i,s,b,start))
        if 63<i<174:add('fx_breeze',2,lambda:_breeze(i,boost),-36)
        if boost and 103<i<188:add('fx_snow',6,lambda:_snow(i,s,b),-47)
    add(who+'_hand',8,lambda:_grip(s,b,cell))
