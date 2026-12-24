"""Dali's second beat. Coordinates follow performance.py: stage points, y down, z toward viewer."""
from copy import deepcopy
from math import sin, cos, pi, radians
from performance import curve, ease, mix, ik, FPS, FLOOR


# Toe leaves first. The shoe rolls about its heel, travels, catches on its toe,
# then lowers its heel onto a fixed mark. Early and late steps have less lift.
_STEPS = [
    (.265, .681, 125.0, .9),
    (.629, 1.024, 101.2, 1),
    (.97, 1.363, 78.3, 1),
    (1.313, 1.735, 58.9, .94),
    (1.673, 2.049, 46, .75),
    (1.992, 2.434, 25, .74),
]


def _foot(t, side):
    x = 146 if side == 1 else 165.5
    ground = FLOOR if side == 1 else FLOOR - 1.3
    for i, (off, hit, landing, amp) in enumerate(_STEPS):
        if side != (1 if i % 2 else -1):
            continue
        u = (t - off) / (hit - off)
        if u <= -.16:
            break
        if u >= 1.19:
            x = landing
            continue
        angle = amp * curve(u, -.16, 0, .06, -13, .26, -8, .56, 7, .82, 15, 1, 11, 1.19, 0)
        lift = amp * curve(u, 0, 0, .2, 3.5, .47, 6, .75, 4.4, 1, 0)
        pivot = curve(u, .18, -8.85, .80, 13.4)
        weight = curve(u, 0, 0, .18, .083, .5, .49, .82, .93, 1, 1)
        theta = radians(angle)
        ax = mix(x, landing, weight) + pivot * (1 - cos(theta)) + 6 * sin(theta)
        ay = ground - lift - pivot * sin(theta) - 6 * cos(theta)
        return ax, ay, angle, lift
    return x, ground - 6, 0, 0


def _pose(t):
    def c(*args):
        return curve(t, *args)
    walk = c(.12,0,.485,1,1.87,1,2.57,0)
    turn = c(.035,.42,.55,.92,1.61,.94,2.14,.55,2.605,0)
    lean = c(.04,0,.217,2.85,.542,-3.25,.82,-1.4,1.19,-2.6,1.72,-1.7,2.18,1.2,2.456,3.3,2.607,-.5,2.8,0)
    sway = c(.04,0,.27,.4,.699,-.81,1.054,.98,1.39,-.96,1.764,.84,2.097,-.51,2.467,.37,2.647,-.04,2.8,0)
    passing = c(.226,0,.456,.69,.704,0,.851,.86,1.045,0,1.209,.95,1.38,0,1.563,.87,1.75,0,1.889,.7,2.08,0,2.276,.43,2.453,0,2.62,.18,2.8,0)
    hx = c(.02,155.25,.161,156.27,.316,153.83,.477,146.2,.681,135.45,1.024,113.2,1.363,89.7,1.735,68.6,2.049,52.2,2.226,46.38,2.43,39.67,2.497,39.38,2.758,40)
    hy = 73.91 + 1.57*walk - 2.68*passing + c(.032,0,.237,1.84,.454,0,2.15,0,2.457,1.16,2.638,.32,2.798,0)
    pitch = c(.025,1.6,.25,6.1,.457,2.25,.708,3.25,.888,.3,1.09,2.1,1.233,-1.48,1.43,1,1.62,-.92,1.876,1.62,2.11,-.27,2.258,-1.88,2.5,1.15,2.716,-3.5,2.8,-3)
    look = c(.015,.58,.15,1,.47,.95,.68,.51,1.6,.33,1.89,.65,2.035,.54,2.234,-.08,2.8,0)
    blink = max(c(p-.063,0,p-.012,1,p+.016,1,p+.1,0) for p in (.193,2.16))
    helmet = c(.055,0,.263,.83,.472,-.25,.65,0,2.239,0,2.52,.76,2.687,-.26,2.8,0) + .39*walk*sin((t-.62)*17.4)
    brow = c(0,.18,.26,-.26,.66,.11,1.76,.03,2.16,.33,2.704,0)
    s = dict(lean=lean,pitch=pitch,turn=turn,look=look,brow=brow,blink=blink,grip=0,reach=0,
             helmet=helmet,alert=0,mouth=0,sway=sway,squat=0,passing=passing)
    b = {}
    def bone(name, a, end, z, dz=0):
        b[name] = [[*a,z],[*end,z+dz]]
    chest = hx+22*sin(radians(lean))+sway*1.31, hy-22*cos(radians(lean))
    head = (chest[0]+3.1 + .75*walk-.58*sway,
            chest[1]-21.74 + c(.02,0,.295,.74,.53,.15,2.17,.2,2.49,.87,2.71,0) + .22*walk*sin(t*17))
    bone('spine',(hx,hy),chest,0)
    bone('head',head,(head[0]+21*sin(radians(pitch)),head[1]-21*cos(radians(pitch))),0)
    for side,k in ((1,'near'),(-1,'far')):
        ax,ay,angle,lift = _foot(t,side)
        s[k+'Roll'],s[k+'Lift'] = angle,lift
        hip = (hx-side*(6.25-3.45*turn), hy-.3+side*.5)
        knee = ik(hip,(ax,ay),12.1,11.7,-1)
        knee = knee[0]-(1-turn)*(2.85+side*2.3), min(86,knee[1])
        bone(k+'Thigh',hip,knee,side*7,side*2)
        bone(k+'Calf',knee,(ax,ay),side*9)
        bone(k+'Boot',(ax,ay),(ax+12*cos(radians(angle)),ay+12*sin(radians(angle))),side*9)

        sx = chest[0]-side*(15.4-7.5*turn)*cos(radians(lean))
        sy = chest[1]-side*(.6+2.5*sway)
        dx = -side*(10-7*turn)+side*13.9*sway
        if side==1:
            wrist = sx+dx, sy+24.35-4.95*sway**2
            elbow = ik((sx,sy),wrist,14.7,17.4,1)
            elbow = mix(sx+dx*.48-5.55,elbow[0],.45),mix(sy+12.33,elbow[1],.52)
        else:
            # Keep the fingers tucked until the left edge of the handle is clear.
            clearance = c(.10,1,.415,.78,.61,0)
            wrist = sx+dx+2-9.64*clearance, sy+23.65-5.1*sway**2-2.15*clearance
            elbow = sx+6.4+dx*.45, sy+10.7
        bone(k+'Sleeve',(sx,sy),elbow,side*15,side*3)
        bone(k+'Arm',elbow,wrist,side*18,side*2)
        bone(k+'Hand',wrist,(wrist[0]+4,wrist[1]+4),side*20)
    return [s,b]


def _blend(a,b,f):
    return [{k:mix(v,b[0][k],f) for k,v in a[0].items()},
            {k:[[mix(q,r,f) for q,r in zip(p,end)] for p,end in zip(v,b[1][k])] for k,v in a[1].items()}]


def _release(bake):
    start,rest=bake[312],_pose(0)
    seq=[deepcopy(start)]
    for i in range(1,49):
        def c(*args):
            return curve(i,*args)
        # Eyes find the bar first, shoulders rise after the fingers have opened.
        f=c(4,0,13,.099,23,.68,34,1.018,40,.987,48,1)
        s,b=_blend(start,rest,f)
        s.update(grip=c(2,1,8,0),reach=c(7,1,13,.84,22,.48,31,.04,37,0),
                 alert=c(0,start[0]['alert'],10,0),brow=c(0,start[0]['brow'],11,-.17,35,.31,48,.18),
                 look=c(0,start[0]['look'],7,.87,19,1,34,.43,48,.58),
                 pitch=c(0,start[0]['pitch'],13,8.9,22,7.1,36,-.3,48,1.6),
                 helmet=c(3,0,13,.72,24,-.42,34,.67,41,-.19,48,0),
                 blink=c(9,0,12,1,13,1,18,0))
        angle=radians(s['pitch'])
        x,y,z=b['head'][0]
        b['head'][1]=[x+21*sin(angle),y-21*cos(angle),z]
        for k in ('near','far'):
            far = k=='far'
            w0=start[1][k+'Hand'][0]
            w1=rest[1][k+'Hand'][0]
            if far:
                wx=c(9,w0[0],15,195,23,184,35,170,41,w1[0]-.85,48,w1[0])
                wy=c(7,w0[1],13,71,21,64,31,66,40,w1[1]+.48,48,w1[1])
            else:
                wx=c(7,w0[0],12,188,20,166,31,136,35,132,44,w1[0]+.68,48,w1[0])
                wy=c(6,w0[1],13,70.25,18,66.43,28,70.21,38,w1[1]+.54,48,w1[1])
            e0=start[1][k+'Arm'][0]
            e1=rest[1][k+'Arm'][0]
            ef=c(6,0,13,.25,23,.69,34,1.04,42,.99,48,1)
            elbow=[mix(e0[0],e1[0],ef),mix(e0[1],e1[1],ef)+sin(pi*ef)*(1.9 if far else 3.22),e0[2]]
            b[k+'Sleeve'][1]=elbow[:]
            b[k+'Arm']=[elbow,[wx,wy,w0[2]]]
            b[k+'Hand']=[[wx,wy,w0[2]],[wx+4,wy+4*(1-s['reach']),w0[2]]]
        seq.append([s,b])
    seq[-1]=rest
    return seq


def clips(bake):
    release = _release(bake)
    walkback = [_pose(i/FPS) for i in range(168)]
    walkback.append(deepcopy(bake[0]))
    return release, walkback


def regrip(bake):
    rest=_pose(0)
    seq=[rest]
    for i in range(1,23):
        s,b=_blend(rest,bake[169+i],ease(i/22))
        s['blink']=0
        seq.append([s,b])
    seq.extend(deepcopy(bake[192:225]))
    return seq
