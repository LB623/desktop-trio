"""Dali thanks his partner with one thumbs-up and a small nod, 75 frames at 60 Hz."""
from copy import deepcopy
from math import atan2, cos, hypot, radians, sin
from performance import curve, ease


def _pose(home, i):
    s, b = deepcopy(home)
    if i in (0, 74):
        return s, b

    def c(*keys):
        return curve(i, *keys)

    def offset(name, end, dx, dy):
        b[name][end][0] += dx
        b[name][end][1] += dy

    # Load the knees first. Both boots stay planted through the nod.
    dip = c(0,0, 7,1, 20,-.26, 31,.23, 44,.02, 54,.12, 66,.55, 74,0)
    open_chest = c(2,0, 8,-.16, 22,1.05, 29,.91, 41,1, 54,.93, 68,-.055, 74,0)
    chin = c(0,0, 9,1, 22,-.23, 27,-.13, 34,.58, 44,-.08, 54,-.01, 67,.49, 74,0)
    side = -1.8*open_chest
    offset('spine',0,side*.4,1.54*dip)
    offset('spine',1,side,2.06*dip)
    for k, sign in [('near',-1),('far',1)]:
        offset(k+'Thigh',0,side*.4,1.54*dip)
        for bone,j in [('Thigh',1),('Calf',0)]:
            offset(k+bone,j,sign*1.46*dip+side*.27,-.36*dip)
    pitch = c(0,-3, 9,4, 23,-6.6, 27,-5.1, 34,3.8, 45,-5.9, 55,-4.8, 68,.4, 74,-3)
    offset('head',0,side*1.4+.48*chin,3.2*chin)
    x,y,z = b['head'][0]
    b['head'][1] = [x+21*sin(radians(pitch)), y-21*cos(radians(pitch)), z]
    s.update(lean=-4.2*open_chest, turn=-.45*open_chest, pitch=pitch,
             sway=-.52*open_chest,
             helmet=c(3,0, 10,1.1, 19,-.22, 25,.45, 30,-.2, 36,.75, 44,-.22, 53,0, 68,.41, 74,0),
             look=c(0,0, 7,.63, 16,.36, 32,.09, 48,.32, 62,.36, 74,0),
             # ink.eye adds .64*alert horizontal points to each pupil.
             alert=c(6,0, 14,-3.4, 29,-3.6, 44,-3.1, 59,-2.65, 64,0),
             brow=c(0,0, 8,-.18, 19,1.05, 32,.76, 47,.96, 59,.55, 74,0),
             blink=c(4,0, 7,1, 8,1, 13,0, 56,0, 60,1, 61,1, 66,0),
             smile=c(6,0, 17,.74, 23,.95, 34,1, 52,.95, 61,.68, 72,0),
             twist=c(4,0, 10,7, 16,-34, 24,-89, 30,-79, 42,-85, 54,-83, 64,-16, 70,3, 74,0),
             thumb=c(13,0, 17,.18, 24,1.04, 30,.98, 46,1, 55,.97, 62,.05, 65,0),
             flash=c(22,0, 27,1, 32,.76, 41,0))

    # Counterbalance the gesture with the near hand moving back toward his belt.
    offset('nearSleeve',0,.64*side,2.04*dip+.8*open_chest)
    for name,j in [('nearSleeve',1),('nearArm',0)]:
        offset(name,j,-.32*open_chest,1.65*dip-.9*open_chest)
    for name,j in [('nearArm',1),('nearHand',0),('nearHand',1)]:
        offset(name,j,2.27*open_chest,1.13*dip-2.46*open_chest)

    # Rotate the two baked arm segments, keeping their projected lengths constant.
    offset('farSleeve',0,5.71*open_chest,1.97*dip-1.1*open_chest)
    origin = b['farSleeve'][0]
    upper = c(0,0, 7,-6, 15,11, 23,37, 30,27, 42,32, 54,29, 66,-4, 74,0)
    lower = c(2,0, 8,-9, 16,60, 24,137, 30,126, 42,132, 53,129, 67,-4, 74,0)
    for name,following,delta in [('farSleeve','farArm',upper),('farArm','farHand',lower)]:
        a,e = home[1][name]
        length = hypot(e[0]-a[0],e[1]-a[1])
        angle = atan2(e[0]-a[0],e[1]-a[1]) + radians(delta)
        end = [origin[0]+length*sin(angle), origin[1]+length*cos(angle), e[2]]
        b[name][1] = end
        b[following][0] = end[:]
        origin = end
    angle = radians(s['twist'])
    b['farHand'][1][:2] = [origin[0]+4*(cos(angle)-sin(angle)),origin[1]+4*(cos(angle)+sin(angle))]
    return s,b


def poses(home):
    return [_pose(home,i) for i in range(75)]


def _salute(ink,b,s):
    # The relaxed fist in ink.arm uses -9 + 5*sway degrees for wrist roll.
    # Keep its original sleeve and knuckles while rolling just this wrist.
    ink.arm(b,dict(s,sway=s['twist']/5),'far')
    t = s['thumb']
    if t <= 0:
        return
    x,y = b['farHand'][0]
    ink.move(x,y,s['twist']-9)
    # The thumb clears the index finger and straightens at its second joint.
    root = 6.82
    tip = 9.13+8.37*t
    pad = 2.16+1.1*t
    upper = -2.48-2.34*t
    back = [(root+1.33,upper-.45*t,tip-4.4*t,upper-1.9*t,tip-1.2*t,upper-.11),
            (tip+.5*t,upper+1.05,tip+.64*t,pad-1.38,tip-.9-1.5*t,pad-.18*t),
            (tip-1.65-1.55*t,pad+.41,8.81,2.46,7.39,2.18)]
    ink.path('df854b',[3,-3,(4.45,-3.5,5.47,upper,root,upper),*back,(5.54,2.92,4.39,1.15,3.31,.7)])
    ink.path('ffb46e',[4.5,-2.44,(5.34,upper+.13,tip-3.1,upper-.7*t,tip-1.69,upper+.64),
                      (tip+.38,upper+1.63,tip-.51,1.33,tip-2.23,1.48),(7.42,1.35),(4.5,-.16)])
    ink.line(ink.INK,1.62,root,upper,*back)
    ink.line('a74730',1.2,7.39,2.18,(5.52,2.95,4.28,1.36,3.32,.7))
    ink.line('ffdc97',1.18,tip-3.6,upper+1.02,(tip-2.6,upper+.71,tip-1.64,upper+1.48))
    if t>.08:
        ink.line('bf5d36',1.08*t,tip-5.8*t,1.82,(tip-5.46*t,.78))
        ink.move(tip-2.62,-1.55,0,t,t)
        ink.box('ffce8d',-1.52,-1.8,3.4,3.21,1.23)
        ink.box('ffe6ac',-.09,-1.44,.94,1.36,.32)
        ink.end()
        # Model the four curled fingers as a compact stack in front of the palm.
        for j in range(4):
            u = 5.24-j*3.19
            v = 6.86-(1.26 if j==0 else .45 if j==3 else 0)
            ink.move(u,v,0,t,t)
            ink.box('ec9854',-1.87,-2.67,3.89,4.33,1.62,.97,'9b472f')
            ink.box('ffbf79',-1.36,-2.26,2.41,2.32,.84)
            ink.end()
    ink.end()


def _grin(ink,b,s):
    g = ease((s['smile']-.49)/.49)
    if g <= 0:
        return
    ink.move(*b['head'][0],s['pitch'])
    ink.move(1.25*s['turn'],.98)
    ink.move(14,12.3+.52*s['brow'],1.7*s['brow'])
    a = -3.0+5*s['smile']
    ink.path('813036',[-8,2-2*s['smile'],(-3,a+2-2.21*g,5,a+1.5-2.45*g,9,-1.4),
                         (6,a+1.5+3.49*g,-4,a+2+3.4*g,-8,2-2*s['smile'])],1.47)
    if g>.19:
        ink.path('fff7d5',[-6.49,.97,(-2,2.47-.54*g,4,2.05-.63*g,7.14,.07),
                          (5.2,1.12+2.24*g,-3.3,2.68+2.47*g,-6.49,.97)])
    ink.end()
    ink.end()
    ink.end()


def draw(ink,bones,s):
    if 'thumb' not in s:
        ink.draw_worker(bones,s)
        return
    x,_ = bones['spine'][0]
    ink.oval('36201831',x+1,97,30,3.6)
    for k in ('far','near'):
        foot = bones[k+'Boot'][0]
        ink.oval('58201831',foot[0]+1,98-(k=='far'),13,1.57)
    _salute(ink,bones,s)
    ink.leg(bones,s,'far')
    ink.leg(bones,s,'near')
    ink.body(bones,s)
    ink.arm(bones,s,'near')
    ink.face(bones['head'][0],s)
    _grin(ink,bones,s)
    if s['flash']>.03:
        x,y = bones['farHand'][0]
        ink.move(x+12.8,y-21,-8,1.16*s['flash'],1.16*s['flash'])
        ink.poly('ffbe16',-1.78,-1.63,(-.18,-6),(1.7,-1.77),(5.6,-.5),(1.58,1.61),(.37,5.48),(-1.56,1.48),(-5.6,0),sw=1.31)
        ink.box('fff8c0',-.9,-1.43,1.7,2.19)
        ink.end()
