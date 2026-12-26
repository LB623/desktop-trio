"""Popcorn and typing, in worker points at 60 Hz. Positive y points down."""
import receive, ambush, forge, glider, ink as p
from performance import curve, ease, mix

TIMING={'cinema':(222,96,118),'type':(214,96,117)}
pulse=receive._pulse
head=receive._head


def _cinema(who,i,caught):
    # Look up, sneak a tub out from the hip, dip a hand and toss a kernel.
    # The bucket is gripped by the left hand and follows its own slower arc.
    c=lambda *keys:curve(i,*keys)
    shock=pulse(i,104,8,16) if caught else 0
    hide=c(114,0,127,1,146,.94,163,.53,179,0) if caught else 0
    bite=pulse(i,122,7,11) if not caught else 0
    chew=sum(pulse(i,t,5,6) for t in (137,151,162)) if not caught else 0
    peek=c(2,0,19,1,41,.1,72,.5,89,0)
    lean=c(0,0,9,2,24,8,38,-3,52,-1,65,-6,80,6,88,1,96,-3,113,-6,
           125,2,138,-1,167,5,178,3,193,-4,205,2,221,0)+3*peek*(who=='aliu')
    dip=c(0,0,10,.64,23,-.24,38,4,52,.14,65,2.3,78,.63,82,2,89,-.39,96,.19,
          116,-.23,129,1,146,.64,170,.42,181,-.1,193,3.9,207,-.21,221,0)
    pitch=c(0,-3,12,-8,23,-14,39,7,49,-7,64,4,77,-5,85,-13,95,-15,
            113,-16,128,-7,145,-12,169,-14,181,-9,193,7,207,-6,221,-3)
    s,b=receive._base(lean-5*shock-8*hide+1.6*bite,
        dip+2.15*shock+4*hide+3*bite+1.13*chew,
        pitch+9*shock+20*hide+7*bite+2.8*chew,
        c(0,0,21,.4,37,2,49,.81,66,1.21,83,1.8,91,.54,179,.55,193,1.85,218,0)+2.3*hide)
    s.update(cross=0,active=c(0,0,30,1,192,1,221,0),
        look=c(0,0,7,-.56,27,-.6,36,.55,45,-.5,55,-.42,64,.61,72,.26,83,-.5,95,-.54,
               117,-.05,132,-.4,175,-.47,188,.63,199,.3,211,0)+.41*shock+.57*hide,
        alert=c(0,0,14,-2,26,-4,35,-9,45,-3,54,-4,64,-8,74,-.74,90,-1.69,98,-3.1,
                115,-5,126,-2,145,-1.8,166,-4,180,-2,194,-8,209,0)-5*shock-5*hide,
        brow=c(0,0,9,.94,25,-.28,39,-.46,51,.87,67,.08,85,.72,96,.92,
               117,.6,141,.31,176,.49,191,-.61,212,.14,221,0)+.39*shock-1.24*hide,
        blink=max(pulse(i,t) for t in (14,37,67,120,161,193,209)),
        helmet=c(26,0,36,1.33,41,-.61,49,0,82,.68,87,-.64,94,.03,119,.86,
                 124,-.22,131,0,191,1.24,198,-.41,204,0)+1.41*shock,
        gasp=c(0,0,17,.51,30,.22,44,0,83,.06,95,.81,115,1,121,.07,126,0)+.54*hide,
        smile=c(37,0,50,.74,76,.51,85,0,124,0,138,.97,171,.85,195,0)*(1-hide))
    k=c(28,0,44,1.04,51,1,180,1,199,0)
    x=c(0,25,25,21,35,20,50,36,64,34,79,37,92,32,113,31,129,36,
        160,35,177,38,194,20,201,21,221,25)-3*shock+6*hide
    y=c(0,74,17,71,34,79,47,67,54,70,65,73,79,69,93,71,114,68,
        131,71,153,68,169,70,182,68,195,80,209,73,221,74)+4*shock-15*hide+2*bite+chew
    angle=c(26,-22,47,6,66,-5,84,5,102,-3,119,1,137,-5,177,4,198,-19)+6*hide
    s.update(tubX=x,tubY=y,tubTilt=angle,tubSize=k)
    # The far hand clears the tub before releasing. Its motion continues after
    # the kernel has left the fingers. On discovery it grabs the opposite rim.
    farX=c(0,67.4,25,73,38,66,47,63,55,52,64,41,70,55,80,73,86,76,96,71,
           112,65,140,66,175,70,192,65,210,69,221,67.4)
    farY=c(0,76.16,24,69,39,74,49,61,57,54,64,62,71,52,79,55,87,40,91,41,
           100,54,115,67,145,70,175,72,192,78,211,74,221,76.16)
    grip=c(11,0,29,1,201,1,221,0)
    ambush.wrists(s,b,(mix(14.6,x-10.4,grip),mix(75.66,y+2.8,grip),(-8+angle*.6)*grip),
        (mix(farX+7*shock,x+11,hide),mix(farY-10*shock,y+2,hide),
         c(0,0,47,-23,65,-41,85,-11,94,12,118,0)-33*hide))
    s.update(front=c(39,0,45,1,110,1,117,0) if not caught else c(39,0,45,1,166,1,173,0),
             palm=c(67,0,78,1,99,1,109,0),hide=hide)
    return s,b


def _typing(who,i,bounce):
    # 42...90 is a seamless 48-frame phrase. Offset impacts and elbow travel
    # leave each hand time to lift while the other pushes its key down.
    c=lambda *keys:curve(i,*keys)
    beats=(48,61,71,83,96,105,113,121,128,134,140,148) if not bounce else (48,61,71,83,96,104)
    left=sum(pulse(i,t,5,6) for t in beats[::2])
    right=sum(pulse(i,t,5,6) for t in beats[1::2])
    work=c(25,0,42,1,104,1,113,0) if bounce else c(25,0,42,1,147,1,159,0)
    shock=pulse(i,120,5,14) if bounce else 0
    stunned=c(105,0,117,1,141,1,160,0) if bounce else 0
    shake=pulse(i,148,7,6) if bounce else 0
    proud=c(145,0,159,1,173,.85,188,0) if not bounce else 0
    swing=right-left
    effort=left+right
    lean=c(0,0,11,3,24,-5,37,2,42,1,90,1,101,2,118,-2,132,1,145,-3,153,4,
           163,0,174,3,186,-4,201,1,213,0)
    dip=c(0,0,9,.43,24,4.56,35,.12,42,1.2,90,1.2,104,2.3,114,.39,140,1,148,3.1,
          158,.03,166,1,173,.34,185,4.8,199,-.19,213,0)
    pitch=c(0,-3,10,-5,24,9,37,1,42,5,90,5,105,8,121,4,147,7,159,-8,173,-4,186,8,201,-5,213,-3)
    s,b=receive._base(lean+2.45*swing-7*shock-2*stunned+7*shake,
        dip+1.21*effort+2.3*shock+2*shake-.58*proud,
        pitch+2.62*swing-14*stunned-5*shock+14*shake-3*proud,
        c(0,0,24,1.73,37,.41,42,.84,90,.84,144,1.71,159,.42,185,1.64,205,0)+.85*effort)
    s.update(active=c(0,0,22,1,189,1,213,0),
        look=c(0,0,10,-.41,22,.74,32,.23,42,.8,90,.8,105,.93,139,.58,154,-.43,
               171,-.31,181,.75,192,.6,203,0)-1.09*stunned,
        alert=c(0,0,7,-2,19,-9.2,31,-5,42,-6.4,90,-6.4,106,-7,122,-4.8,152,-5.71,
                163,-1.28,178,-6,188,-9,202,0)+2.42*swing-1.4*stunned,
        brow=c(0,0,8,.97,23,-.31,36,.61,42,-.43,90,-.43,114,-.68,144,-.41,156,.6,
               171,.24,186,-.5,206,0)+1.6*stunned-.63*shake,
        blink=max(pulse(i,t) for t in (13,28,118 if bounce else 101,148,169,186)),
        helmet=c(0,0,22,1.13,29,-.71,41,0,90,0,107,.53,118,1.85,125,-.43,138,.07,
                 149,1.09,155,-.37,169,0,184,.81,189,-.46,201,0)+.46*effort,
        gasp=c(0,0,10,.37,18,0)+.91*stunned,
        smile=c(25,0,34,.68,42,.26,90,.26,100,0)+proud,
        cross=.91*stunned)
    x=c(0,20,20,23,32,39,42,44,90,44,105,43,131,45,147,42,164,45,173,43,
        189,22,200,24)+.73*swing-2*shock
    y=c(0,73,22,81,35,69,42,74,90,74,111,72,144,73,150,75,161,69,173,73,188,81,198,75)+1.67*effort+2*shock
    a=c(0,-19,23,-20,35,6,42,-2,90,-2,108,2,129,-1,149,1,160,-4,171,-1,193,-22)+2.44*swing+6*shock
    k=c(17,0,34,1.03,41,1,174,1,192,0)
    s.update(keysX=x,keysY=y,keysTilt=a,keysSize=k,left=left,right=right,work=work)
    grip=c(8,0,21,1,189,1,209,0)
    reach=c(14,0,29,1,176,1,195,0)
    # Palm centre to key cap is 9.5 points. The fast return stroke lifts
    # both elbow and wrist, but the board stays supported on the bib.
    dx=curve(i,42,0,48,-2,62,1.6,71,4,83,2,90,0,103,-2,124,2,138,-3,151,0)
    near=(mix(14.6,x-13*k+dx*work,grip),mix(75.66,y-3-11*work+7*left-5*shock,grip),-19*grip)
    # Reach the red key before it pops. The far hand springs open after contact.
    tap=pulse(i,104,7,7) if bounce else 0
    far=(mix(67.4,x+14*k-dx*work+6*stunned+6.1*tap,reach),
         mix(76.16,y-5-10*work+7*right-10*stunned-8*proud+1.61*tap,reach),-31*reach)
    ambush.wrists(s,b,near,far)
    s.update(front=c(13,0,22,1,186,1,194,0),palm=c(106,0,112,1,148,1,155,0) if bounce else 0)
    return s,b


def pose(key,who,i,boost):
    branch=boost and i>TIMING[key][1]
    return (_cinema if key=='cinema' else _typing)(who,i,branch)


def _corn(x,y,r=0,k=1):
    p.move(x,y,r,k,k)
    p.path('ef942e',[-4,-.4,(-5,-3,-2,-4,-1,-3),(0,-6,4,-4,3,-1),
                      (6,0,4.7,3.2,2,3),(1,5,-4,4,-3,2),(-5,2,-5,0,-4,-.4)],1.34)
    p.poly('ffe692',-3,.8,(-5,-2,-2,-3,-1,-2),(0,-5,3,-4,2,-.31),
           (5,-.81,4,2,2,2),(0,.3,-2,3,-3,.8))
    p.oval('fffde0',.71,-1.59,1.25,1.65)
    p.oval('b35a23',0,1.59,1.04,.81)
    p.end()


def _bucket(s):
    k=s['tubSize']
    p.move(s['tubX'],s['tubY'],s['tubTilt'],k,k)
    p.path('c32637',[-13,-10,(13,-10),(10,11),(8,14,-8,14,-10,11),(-13,-10)],1.94)
    p.poly('fa493a',-12,-9,(10,-9),(8,10),(-9,10))
    for j in (-1,0,1):
        p.poly('fff2cb',9*j-2.1,-9,(9*j+2.1,-9),(7*j+1.63,11),(7*j-1.63,11))
    p.line('ff9f66',1.13,-7,11.6,(7,11.6))
    for u,v,r,k in [(-8,-13,1,.94),(-3,-16,-14,1),(3,-15,32,.91),(9,-11,4,.91),
                    (-3,-11,-8,.98),(4,-11,37,1)]:
        _corn(u,v,r,k)
    p.box('fff5d4',-14,-11,28,4,1.5,1.46)
    p.line('efa568',.92,-12,-8,(12,-8))
    forge._glint(0,1.9,1.23)
    p.end()


def _kernel(i,s,b,caught):
    # The arc leaves the palm at frame 86. At frame 118 it meets the
    # actor's moving mouth, or bounces off his nose and back into the tub.
    c=lambda *keys:curve(i,*keys)
    k=c(64,0,69,1,115,1,120,0) if not caught else c(64,0,69,1,138,1,143,0)
    if i<=86:
        x,y=b['farHand'][0]
        x+=c(64,-2,72,3,86,4)
        y-=c(64,1,73,7,86,7.6)
        a=c(64,-42,86,13)
    else:
        t=(i-86)/32
        u,v=head(s,b,14+1.25*s['turn'],4 if caught else 13.7+.52*s['brow'])
        h=ease((i-102)/16)
        x=mix(80+7*t-29*t*t,u,h)
        y=mix(34-177*t*(1-t)+6*t,v,h*h)
        a=13+375*t
        if i>118 and caught:
            t=(i-118)/25
            x=mix(u,s['tubX']+3,t)
            y=mix(v,s['tubY']-14,t)-55*t*(1-t)
            a=388-260*t
    _corn(x,y,a,k)


def _keycap(x,y,r,k):
    p.move(x,y,r,k,k)
    p.box('a5233a',-5,-5,10,11,1.71,1.33)
    p.box('ff5246',-4.4,-4.56,8.8,8.1,1.33)
    p.line('ffa879',.98,-3,-3,(2,-3))
    p.line('fff7db',1.54,-1.64,-1.84,(1.55,1.57))
    p.line('fff7db',1.54,1.55,-1.84,(-1.64,1.57))
    p.end()


def _keyboard(who,i,s,bounce):
    k=s['keysSize']
    p.move(s['keysX'],s['keysY'],s['keysTilt'],k,k)
    p.box('423351',-26,-9,52,21,3.25,1.93)
    p.box('736f91',-25.5,-9.12,51,17.9,2.48,1.03)
    p.line('c0cee2',1.34,-23,-8,(23,-8))
    p.line('998aa1',.82,-22,10,(20,10))
    accent={'dali':'ffb832','aliu':'6ee8de','laojiao':'ff8260','xiaoman':'e196ff'}[who]
    for j in range(3):
        for n in range(10):
            x=-21.6+n*4.8
            y=-5.5+5*j
            if n in (8,9) and j<2: continue
            if 3<=n<=6 and j==2:continue
            span=18.44 if n==2 and j==2 else 4
            press=s['left'] if n in (1,2,3) else s['right'] if n in (6,7,8) else 0
            z=press if j==0 else 0
            col=accent if (n==0 or n==2 and j==2) else 'fff7e8' if j==0 else 'e3e3dc'
            p.box('383550',x-2.36,y-1.7,span+.72,4.79,.59)
            p.box('ad9db2',x-1.92,y-1.31+z,span,3.69-z,.43)
            p.box(col,x-1.92,y-1.63+z,span,2.67,.53)
    p.box('28223e',15.33,-7.5,9.94,9.5,1.4)
    if not bounce or i<=104 or i>=172:
        _keycap(20,-3+.84*s['right'],0,.86)
    p.end()


def _escape(i,s,b):
    # The red key seats on the brim, rides along with the head, then
    # springs back into its own slot when the worker shakes his cap.
    x,y=head(s,b,11,-9+s['helmet'])
    dx,dy=glider._roll(20,-3+.84*s['right'],s['keysTilt'])
    u=s['keysX']+dx
    v=s['keysY']+dy
    a=s['pitch']+11
    if i<117:
        t=(i-104)/13
        x=mix(u,x,t)+6*t*(1-t)
        y=mix(v,y,t)-71*t*(1-t)
        a=mix(s['keysTilt'],360+a,t)
        k=mix(.86,1.18,ease(2*t))
    elif i<=146:
        k=1.18+.15*pulse(i,119,2,5)
        a+=9*pulse(i,120,3,5)
    else:
        t=(i-146)/26
        x=mix(x,u,t)+59*t*(1-t)
        y=mix(y,v,t)-152*t*(1-t)
        a=mix(a,s['keysTilt']+540,t)
        k=mix(1.18,.86,ease(t))
    _keycap(x,y,a,k)


def _fingers(b,side,active,press,angle):
    if active<=0:return
    x,y=b[side+'Hand'][0]
    u,v=b[side+'Arm'][0]
    p.ctx.saveLayerAlpha(None,round(255*ease(active)))
    for color,w in [(p.INK,13.8),('ca7143',11.1),('f5a461',9.3)]:
        p.line(color,w,u,v,(x,y))
    p.move(x,y,angle,1 if side=='near' else -1,1)
    p.oval('d97744',0,0,7.59,7.21,1.51)
    p.oval('ffb96e',.4,-1.16,6.81,5.55)
    for j in range(3):
        h=(6.16,7.62,6.75+2.61*press)[j]
        u=-6.41+4.29*j
        p.box('be5b37',u,-1.62,4.74,h+1.6,1.98,1.04)
        p.box('ffaf64',u+.22,-2,4.13,h+.74,1.86)
        p.box('ffd78d',u+.92,-.83,2.31,1.73,.87)
    p.oval('ffbc74',5.62,-2.44,3.4,2.67,1.19)
    p.end()
    p.ctx.restore()


def _hands(key,s,b):
    if key=='cinema':
        _fingers(b,'near',s['tubSize'],0,-39+s['tubTilt']*.72)
        _fingers(b,'far',s['front']*ease(4*(1-s['palm'])),0,24)
    else:
        _fingers(b,'near',s['front'],s['left'],-10)
        _fingers(b,'far',s['front']*ease(4*(1-s['palm'])),s['right'],13)
    if s['palm']>0:receive._overlay('aliu',dict(s,palm=ease(s['palm'])),b)


def _effects(key,i,s,b,boost):
    x,y=b['head'][0]
    if key=='cinema' and boost:
        k=curve(i,106,0,120,1,142,.91,156,0)
        if k:
            p.move(x-19,y+curve(i,106,1,132,9,156,17),-5,k,k)
            p.path('6facef',[0,-5,(2,-1,6,4,1,6),(-4,7,-5,2,0,-5)],1.18)
            p.oval('dbfbff',-1.2,2.7,1,1.4)
            p.end()
    elif key=='type' and boost:
        for t,u,v in [(119,-23,-25),(122,30,-27),(128,-11,-37),(154,-26,-24)]:
            forge._glint(x+u,y+v-(i-t)*.26,1.13*pulse(i,t,4,10))
    else:
        at=128 if key=='cinema' else 155
        for t,u,v in [(at,35,-9),(at+8,40,-23),(at+15,27,-32)]:
            forge._glint(x+u,y+v-(i-t)*.33,1.05*pulse(i,t,6,9))


def layers(key,who,i,boost,s,b,add,hold=False):
    if not hold:add('prop_'+who+'Shadow',1,lambda:forge._shadow(b))
    add(who,3,lambda:receive._body(who,s,b),-1)
    if not hold:
        if key=='cinema' and s['tubSize']>0:
            add('prop_popcorn',5,lambda:_bucket(s))
        elif key=='type' and s['keysSize']>0:
            add('prop_keyboard',5,lambda:_keyboard(who,i,s,boost))
    if s['front']>0 or s['palm']>0 or s.get('tubSize',0)>0:
        add(who+'_hand',6,lambda:_hands(key,s,b))
    if hold:return
    if key=='cinema' and 64<i<(143 if boost else 120):
        add('prop_kernel',7,lambda:_kernel(i,s,b,boost),-32)
    if key=='type' and boost and 104<i<172:
        add('prop_escape',7,lambda:_escape(i,s,b),-21)
    if 103<i<181:add('fx_showtime',8,lambda:_effects(key,i,s,b,boost),-29)
