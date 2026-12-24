"""A loose grip on the bib, one balancing arm, and a two-foot landing at 60 Hz."""
from copy import deepcopy
from math import radians, sin, cos, pi
from performance import curve, ease, mix
from actions import joint
from character import arm


def _shoe(home, s, b, k, lift, swing, bend, roll):
    # At either end, roll on the edge of the sole. Move the ankle sideways
    # only while airborne, so neither the toe nor the heel drifts on contact.
    near = k == 'near'
    pivot = 13.4 if near else -8.85
    angle = radians(roll)
    arc = swing*swing
    x = pivot*(1-cos(angle))+6*sin(angle)
    y = 6*(1-cos(angle))-pivot*sin(angle)
    x += (-6.48 if near else 9.65)*lift + (9.28 if near else 10.35)*swing
    y -= (5.45 if near else 3.72)*lift + 1.39*arc
    for name, end in [('Calf',1),('Boot',0),('Boot',1)]:
        joint(b,k+name,end,x,y)
    joint(b,k+'Boot',1,12*(cos(angle)-1),12*sin(angle))
    s[k+'Roll'] = roll
    s[k+'Lift'] = -y
    u,v = home[1][k+'Thigh'][1][:2]
    u += (4.5 if near else 5.0)*lift + 8.15*swing + (-3.34 if near else 4.39)*bend
    v -= (5.83 if near else 2.89)*lift + 1.21*arc + (1.34 if near else .41)*bend
    for name, end in [('Thigh',1),('Calf',0)]:
        b[k+name][end][:2] = [u,v]


def _pose(home, *, lift, kick, trail, front, reach, grasp, bend, nod, pitch,
          cap, gaze, blink, brow, gasp, shade, swing=0):
    # The body hangs off the neck. Legs travel on a longer arc than the belt.
    s,b = deepcopy(home)
    turn = -13.25*swing + 5.17*bend - 1.1*lift
    tilt = radians(turn)
    drop = 1.07*lift + 4.86*bend - 22*(1-cos(tilt))
    hip = 5.76*swing - .93*bend + .6*lift
    shoulder = hip+22*sin(tilt)
    dy = 1.07*lift + 4.86*bend
    joint(b,'spine',0,hip,drop)
    joint(b,'spine',1,shoulder,dy)
    angle = radians(pitch)
    joint(b,'head',0,.49*swing + 1.03*bend, nod)
    hx,hy,hz = b['head'][0]
    b['head'][1] = [hx+21*sin(angle),hy-21*cos(angle),hz]
    s.update(lean=turn,pitch=pitch,helmet=cap,look=gaze,blink=blink,
             brow=brow,turn=-.21*lift+.14*swing,sway=-.59*swing,
             gasp=gasp,shade=shade,reach=0,grip=0,
             clutch=grasp,spread=reach,alert=-5.31*gasp-2.87*swing)
    for k,sign in [('near',-1),('far',1)]:
        joint(b,k+'Thigh',0,hip,drop+sign*6.25*sin(tilt))
        joint(b,k+'Sleeve',0,shoulder+sign*2.12*reach,
              dy+sign*15*sin(tilt)-sign*1.05*reach)

    _shoe(home,s,b,'near',kick,swing,bend,front)
    _shoe(home,s,b,'far',trail,swing,bend,-9.12*trail-13.1*swing)

    # The near fist pulls the strap while the opposite arm opens for balance.
    # Rotate the near wrist with the bib, keeping the grip in the same local place.
    x,y = b['spine'][0][:2]
    a = radians(.81*turn)
    tx,ty = -10.21+3.7*s['turn']+1.25*s['sway'], -11.48
    target = (x+tx*cos(a)-ty*sin(a), y+tx*sin(a)+ty*cos(a))
    ex,ey = home[1]['nearArm'][0][:2]
    wx,wy = home[1]['nearHand'][0][:2]
    arm(b,'near',(ex+3.35*grasp+2.68*swing+.86*bend,
                  ey+4.13*grasp+3.52*swing+2.21*bend),
        (mix(wx+1.26*bend,target[0],grasp),
         mix(wy+3.13*bend,target[1],grasp)-1.56*sin(grasp*pi)))
    ex,ey = home[1]['farArm'][0][:2]
    wx,wy = home[1]['farHand'][0][:2]
    arm(b,'far',(ex+6.22*reach+1.5*swing+1.18*bend,
                 ey-3.71*reach-4.47*swing+2.85*bend),
        (wx+14.38*reach+4.04*swing+2.87*bend,
         wy-9.46*reach-6.02*swing+2.74*bend-2.25*sin(reach*pi)))
    s['nearWrist']=(-91+.81*turn)*grasp
    s['farWrist']=-53*reach-17*swing
    for k in ('near','far'):
        wx,wy=b[k+'Hand'][0][:2]
        r=radians(s[k+'Wrist'])
        b[k+'Hand'][1][:2]=[wx+4*(cos(r)-sin(r)),wy+4*(cos(r)+sin(r))]
    return [s,b]


def _swing(home, d):
    return _pose(home,lift=1,kick=1,trail=1,front=22-11*d,
                 reach=1,grasp=1,bend=0,nod=.24,pitch=-3.26-1.7*d,
                 cap=-.38,gaze=-.315+.19*d*d,blink=0,brow=.99-.19*d,
                 gasp=.85+.1*d*d,shade=0,swing=d)


def _pick(home,i):
    def c(*keys): return curve(i,*keys)
    return _pose(home,lift=c(0,0,3,-.37,8,1.18,12,1),
                 kick=c(3,0,9,1.11,12,1),trail=c(4,0,10,1.04,12,1),
                 front=c(2,0,8,25.41,12,22),
                 reach=c(0,0,8,1.075,12,1),grasp=c(1,0,9,.956,12,1),
                 bend=0,nod=c(0,0,3,-.86,8,.61,12,.24),
                 pitch=c(0,-3,5,-7.62,10,-2.95,12,-3.26),
                 cap=c(0,0,3,.5,7,-.79,12,-.38),
                 gaze=c(0,0,4,-.47,12,-.315),
                 blink=c(0,0,2,.65,5,0),brow=c(0,0,6,1.39,12,.99),
                 gasp=c(1,0,8,1.14,12,.85),shade=c(0,1,3,0))


def _land(home,i):
    def c(*keys): return curve(i,*keys)
    return _pose(home,lift=c(0,1,4,.32,8,0),
                 kick=c(0,1,5,0),trail=c(0,1,4,0),
                 front=c(0,22,5,7,7,0),
                 reach=c(0,1,4,.87,10,.49,18,.08,25,0),
                 grasp=c(0,1,5,.98,11,.35,17,-.072,22,.019,26,0),
                 bend=c(3,0,9,1,16,-.16,21,.083,26,0),
                 nod=c(0,.24,4,.91,10,7.62,17,-1.19,22,.61,26,0),
                 pitch=c(0,-3.26,5,1.8,11,10.48,17,-5.2,22,-1.79,26,-3),
                 cap=c(0,-.38,5,-.72,11,1.62,17,-.26,23,.16,26,0),
                 gaze=c(0,-.315,4,.93,13,.89,20,.13,26,0),
                 blink=c(5,0,8,1,10,1,15,0),
                 brow=c(0,.99,5,.54,9,-.74,17,.21,26,0),
                 gasp=c(0,.85,4,.74,8,0),shade=c(4,0,7,1))


def clips(home):
    swing = [_swing(home,(i-20)/20) for i in range(41)]
    pickup = [deepcopy(home)] + [_pick(home,i) for i in range(1,12)] + [deepcopy(swing[20])]
    land = [deepcopy(swing[20])] + [_land(home,i) for i in range(1,26)] + [deepcopy(home)]
    return dict(pickup=pickup,swing=swing,land=land)


def _palm(ink,b,s):
    f = ease((s['spread']-.14)/.86)
    ink.arm(b,dict(s,sway=s['farWrist']/5),'far')
    if f<=0: return
    # The fingertips fan out at different angles behind the near edge of the palm.
    x,y=b['farHand'][0]
    ink.move(x,y,s['farWrist']-9)
    ink.ctx.saveLayerAlpha(None,round(ease(3.2*f)*255))
    for x,angle,length in [(-4.05,16,5.3),(-.62,5,6.44),(2.88,-11,5.97),(5.72,-25,4.18)]:
        ink.move(x,4.23,angle*f)
        ink.box('dc7c49',-1.98,-1.21,4.21,5.41+length*f,2,1.32)
        ink.box('f9aa63',-1.34,-1.47,2.78,4.91+length*f,1.32)
        ink.box('ffd086',-.58,length*f+.84,1.41,1.18,.42)
        ink.end()
    ink.oval('df854b',.74,3.88,5.92,2.89)
    ink.line('b85838',.98,-3,4.12,(-2.21,2.52,.33,1.46,1.29,2.14))
    ink.ctx.restore()
    ink.end()


def draw(ink,bones,s):
    if 'shade' not in s:
        ink.draw_worker(bones,s)
        return
    a=s['shade']
    if a>0:
        x=bones['spine'][0][0]
        ink.oval('%02x201831'%round(54*a),x+1,97,30,3.6)
        for k in ('far','near'):
            x=bones[k+'Boot'][0][0]
            ink.oval('%02x201831'%round(88*a),x+1,98-(k=='far'),13,1.57)
    _palm(ink,bones,s)
    ink.leg(bones,s,'far')
    ink.leg(bones,s,'near')
    ink.body(bones,s)
    ink.arm(bones,dict(s,sway=s['nearWrist']/5),'near')
    ink.face(bones['head'][0],s)
    # The startled mouth opens from the centre of the original frown.
    g=s['gasp']
    if g>0:
        ink.move(*bones['head'][0],s['pitch'])
        ink.move(14+1.25*s['turn'],13.28+.52*s['brow'],1.7*s['brow'])
        ink.ctx.saveLayerAlpha(None,round(ease(g*2.6)*255))
        ink.line('ffbf7d',3,-8,2,(-3,-1,5,-2.5,9,-1.4))
        ink.oval('ffbf7d',0,.13,8.82,3.2)
        ink.oval('77303b',1.6,.6,6.17-2.64*g,.17+3.68*g,1.47)
        ink.oval('f2775f',1.27,.6+g*1.62,(4.89-2.68*g)*g,1.01*g)
        ink.ctx.restore()
        ink.end()
        ink.end()
