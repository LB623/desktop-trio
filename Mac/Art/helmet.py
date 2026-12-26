"""A slipped hardhat. Stage coordinates are points, positive Y down. The feet never move."""
from performance import curve, mix, radians, sin, cos, hypot


def _rotate(x, y, deg):
    a = radians(deg)
    return x*cos(a)-y*sin(a), x*sin(a)+y*cos(a)


def _rim(head, s):
    # Midpoint of the curved left visor, in the same local space as ink.helmet.
    angle = s['pitch'] + s['hatTilt']
    dx, dy = _rotate(-16.4, .12, angle + 2.35 + .6*s['turn'])
    u, v = _rotate(-1, -.48+s['helmet'], angle)
    return head[0]+s['hatShift']+u+dx, head[1]+v+dy


def poses(home):
    frames = []
    for i in range(91):
        s = home[0].copy()
        b = {name:[list(a),list(z)] for name,(a,z) in home[1].items()}
        if i in (0,90):
            frames.append((s,b))
            continue

        def beat(*keys):
            return curve(i,*keys)

        def offset(k, n, x, y):
            b[k][n][0] += x
            b[k][n][1] += y

        # Notice, tuck the chin, grip the rim, straighten it, then take a breath.
        glance = beat(1,0,7,1,27,.94,40,.77,49,.48,55,.92,59,.88,66,0)
        press = beat(2,0,9,.57,16,.19,30,.32,39,.85,48,-.17,54,.18,62,-.1,74,.22,83,-.05,90,0)
        reach = beat(13,0,20,.21,29,.81,36,1,54,1,64,.7,75,.08,80,0)
        s.update(
            hatTilt=beat(1,0,10,-12,16,-9.5,25,-10.7,36,-10.7,39,-11.8,48,1.89,53,-.77,60,.34,67,0),
            hatShift=beat(1,0,11,-2.34,17,-1.82,37,-1.91,48,.32,53,-.27,62,0),
            helmet=beat(1,0,9,3.38,15,2.08,22,2.6,36,2.65,39,3.18,47,-.94,53,.53,59,-.24,66,0),
            pitch=beat(2,-3,9,2.8,17,-2.76,28,.8,40,4.87,49,-3.28,54,-.9,64,-6.67,74,-5.55,84,-2.4,90,-3),
            brow=beat(0,0,6,.59,15,-.59,34,-.4,42,-.57,53,.37,65,.6,77,.14,90,0),
            blink=beat(8,0,11,1,12,1,16,0,40,0,44,1,47,1,52,0),
            smile=beat(52,0,63,.81,71,.77,86,0),
            look=beat(0,0,6,-.36,26,.09,39,.22,53,-.31,61,-.28,68,-.17,86,0),
            glance=glance, pinch=beat(29,0,36,1,52,1,60,0),
            palm=beat(15,0,23,.55,30,1,59,1,66,.48,73,0),
            fore=beat(15,0,18,.14,22,1,68,1,71,.27,74,0),
            lean=beat(2,0,11,-2,22,.15,38,-2.42,49,.8,66,-1.26,77,.46,90,0),
            sway=beat(5,0,20,.47,37,.19,48,-.29,74,.25,85,-.04,90,0)
        )
        side=beat(3,0,11,-.76,23,1.66,38,1.1,49,2.39,61,1.42,76,-.56,90,0)
        offset('spine',0,side*.39,2.68*press)
        offset('spine',1,side,3.08*press-.45*reach)
        for k,d in [('near',-1), ('far',1)]:
            offset(k+'Thigh',0,.39*side,2.68*press)
            for name,n in [('Thigh',1),('Calf',0)]:
                offset(k+name,n,d*2.16*press+.25*side,-.64*press)
            offset(k+'Sleeve',0,side+reach*.51,3.08*press+d*reach*3.34)

        offset('head',0,side+1.33*reach,3.89*press+1.5*reach)
        head=b['head'][0]
        dx,dy=_rotate(0,-21,s['pitch'])
        b['head'][1][:2]=[head[0]+dx,head[1]+dy]
        for name,n in [('Sleeve',1),('Arm',0)]:
            offset('far'+name,n,side*.55+reach*1.2,2.7*press+reach*.82)
        for name,n in [('Arm',1),('Hand',0),('Hand',1)]:
            offset('far'+name,n,side*.55-3.32*reach,2.75*press-1.57*reach)

        # The palm sweeps across the chest. During contact its socket is in
        # helmet coordinates, so it tracks both the tilt and the little rebound.
        rx,ry=_rim(head,s)
        ex=beat(12,0,21,.4,30,.25,37,1.08,47,1.48,59,.63,69,-.14,77,.64,90,0)
        ey=beat(12,0,18,.13,25,-2.23,35,-4.57,39,-3.15,48,-10.31,54,-9.1,62,-6.5,72,-.04,78,1.21,87,0)
        for name,n in [('nearSleeve',1),('nearArm',0)]:
            offset(name,n,ex,ey)
        follow=beat(24,0,33,1,56,1,65,0)
        wx=beat(12,14.6,15,14.06,22,25.2,27,29.45,34,25,56,24.7,63,26.83,67,24.12,74,13.8,78,13.14,86,14.9,90,14.6)
        wy=beat(12,75.66,15,76.14,21,65.88,27,50.72,34,41.31,56,35.97,63,48.03,73,73.6,78,76.84,85,75.32,90,75.66)
        wx=mix(wx,rx-1.67,follow)
        wy=mix(wy,ry+4.89,follow)
        elbow=b['nearArm'][0]
        length=hypot(wx-elbow[0],wy-elbow[1])
        # Only the elbow compensates when the rim is pushed all the way up.
        excess=.46*(length-16.85+hypot(length-16.85,1.16))*reach/length
        for name,n in [('nearSleeve',1),('nearArm',0)]:
            offset(name,n,(wx-b['nearArm'][0][0])*excess,(wy-b['nearArm'][0][1])*excess)
        roll=beat(12,-9,19,-25,26,-101,34,-149,41,-151,49,-137,56,-139,65,-71,76,-5.5,83,-12,90,-9)
        s['wrist']=roll
        b['nearHand'][0][:2]=b['nearArm'][1][:2]=[wx,wy]
        dx,dy=_rotate(4,4,roll+9)
        b['nearHand'][1][:2]=[wx+dx,wy+dy]
        frames.append((s,b))
    return frames


def draw(ink,bones,s):
    if 'hatTilt' not in s:
        ink.draw_worker(bones,s)
        return
    x=bones['spine'][0][0]
    ink.oval('36201831',x+1,97,30,3.6)
    for k in ['far','near']:
        ink.oval('58201831',bones[k+'Boot'][0][0]+1,98-(k=='far'),13,1.57)
    ink.arm(bones,s,'far')
    ink.leg(bones,s,'far')
    ink.leg(bones,s,'near')
    ink.body(bones,s)
    arm=dict(s,sway=(s['wrist']+9)/5)
    ink.arm(bones,arm,'near')
    head=bones['head'][0]
    # Suppress the built-in cap outside the 102 pt canvas, then give it its
    # own pivot. The approved eye shader uses the alert parameter for lateral gaze.
    ink.face(head,dict(s,helmet=162,alert=-9.96*s['glance']))
    ink.move(head[0]+s['hatShift'],head[1],s['pitch']+s['hatTilt'])
    ink.helmet(s)
    ink.end()
    f=s['palm']
    if s['fore']>0:
        # On the upswing the raised forearm is in front of both cuff and cheek.
        # The normal near arm remains behind it, including the padded sleeve.
        wx,wy=bones['nearHand'][0]
        elbow=bones['nearArm'][0]
        length=hypot(wx-elbow[0],wy-elbow[1])
        ink.ctx.saveLayerAlpha(None,round(s['fore']*255))
        ink.move(*elbow,ink.link(elbow,(wx,wy)))
        ink.path(ink.SKIN,[-7.5,0,(-8.35,5,-5.8,length,-5.55,length+1),(5.72,length),
                         (6.39,length*.37,8,.73,7.06,-.98),(5.32,-9,-7.2,-8,-7.5,0)],1.89)
        ink.line('e7864d',1.67,-5.71,-.17,(-6.45,length*.34,-4.21,length*.86))
        ink.line('ffcd88',2.45,3.86,-1.89,(5.47,.37,3.76,length*.85))
        ink.end()
        ink.move(wx,wy,s['wrist'])
        ink.path(ink.SKIN,[-6.1,-3,(-8.1,2,-6.64,6.5,-4.22,7.85),(-2,9,0,8.45,1,7.85),
                          (3.22,8.31,5,7.33,5.23,6),(7.5,5.45,7.5,2.42,7.22,.63),
                          (7,-6.58,1.1,-8.8,-3.6,-7)],1.71)
        ink.oval(ink.SKIN,-.72,-3.12,5.74,4.52)
        ink.oval('ffcc83',2.6,-2.6,2.51,1.31)
        ink.path(ink.SKIN,[3,-3,(10,-3,10,1.3,7.17,2.3),(5.54,2.92,4.39,1.15,3.31,.7)],1.17,'9f4535')
        ink.line(ink.INK,1.48,6.82,-2.48,(9.55,-1.66,9.82,1,7.45,2.18))
        ink.line('ffdc97',1.02,5.44,-1.45,(7.31,-1.11))
        ink.end()
        ink.ctx.restore()
        if f<=0:
            return
        g=s['pinch']
        ink.move(wx+1.7,wy-4.9,-21 + .66*s['hatTilt'],f,f)
        for j in (-1,0,1):
            ink.move(j*3.49,abs(j)*1.28,-j*12*(1-g))
            ink.box('d66a39',-2.23,-2.65,4.6,6.65-1.15*g,2,1.38)
            ink.box(ink.SKIN,-1.9,-2.12,3.73,6.69-1.3*g,1.8)
            ink.box('ffdb95',-.88,-1.56,1.74,1.3,.4)
            ink.end()
        ink.end()
