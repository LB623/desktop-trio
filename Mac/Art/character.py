"""Dali's personal gestures over the original rig. Stage coordinates in points, Y down."""
from copy import deepcopy
from math import sin, cos, radians, pi
from performance import curve, mix, ease
from actions import joint

def stance(home, hip, drop, lean, nod, pitch, sway=0):
    s,b=deepcopy(home)
    s.update(pitch=pitch,lean=lean,sway=sway)
    shoulder=hip+22*sin(radians(lean))
    dy=drop+22*(1-cos(radians(lean)))
    joint(b,'spine',0,hip,drop)
    joint(b,'spine',1,shoulder,dy)
    x,y,z=b['head'][0]
    x+=shoulder+.12*(pitch+3)
    y+=dy+nod
    b['head']=[[x,y,z],[x+21*sin(radians(pitch)),y-21*cos(radians(pitch)),z]]
    for side,k in ((1,'near'),(-1,'far')):
        joint(b,k+'Thigh',0,hip,drop)
        # Let the knees take compression while keeping the soles planted.
        for part,i in [('Thigh',1),('Calf',0)]:
            joint(b,k+part,i,hip*.6-side*.75*drop,-.11*drop)
        joint(b,k+'Sleeve',0,shoulder,dy-side*2*sway)
        for part,i in [('Sleeve',1),('Arm',0)]:
            joint(b,k+part,i,shoulder*.8-side*.38*drop,dy*.71-side*sway)
        for part,i in [('Arm',1),('Hand',0),('Hand',1)]:
            joint(b,k+part,i,shoulder*.52-side*.55*drop,dy*.58-side*.7*sway)
    return s,b

def arm(b,k,elbow,hand):
    for name,p,target in [('Sleeve',1,elbow),('Arm',0,elbow),('Arm',1,hand),('Hand',0,hand)]:
        b[k+name][p][:2]=target
    b[k+'Hand'][1][:2]=[hand[0]+4,hand[1]+4]

def ready(home,i):
    # The receiving palm comes up first. The fist hits it, recoils, then taps again.
    def c(*p):return curve(i,*p)
    weight=c(0,0,13,-2.6,26,2.2,34,.3,44,1.7,57,1.3,74,-.6,91,0)
    drop=c(0,0,11,1.8,21,.12,28,2.38,37,.35,45,1.61,58,-.82,74,1.3,86,-.24,93,0)
    s,b=stance(home,weight,drop,c(0,0,15,-3,27,6.7,36,2,45,5,57,1,77,2,93,0),
               c(0,0,14,1,24,.41,30,1.02,38,0,46,.84,60,-.47,73,.51,93,0),
               c(0,-3,15,7,30,12,39,5,46,8.4,60,-4.8,74,-1,93,-3),
               c(0,0,18,.55,29,-.41,40,.32,48,-.21,78,.18,93,0))
    s.update(blink=c(0,0,4,1,6,1,11,0,23,0,26,1,27,1,31,0,48,0,51,1,53,1,58,0),
             look=c(0,0,9,1,45,.96,53,.34,76,.46,93,0),
             brow=c(0,0,10,-.57,28,-1.12,51,-.67,65,.68,93,0),
             helmet=c(7,0,13,.45,22,-.34,29,1.16,37,-.32,46,.79,54,0,74,.33,88,0),
             smile=c(36,0,57,.95,69,.81,85,0))
    # The elbow leads the backswing and lags on contact. Keep knuckles tangent.
    a,d=b['nearHand'][0][:2]
    u,v=b['farHand'][0][:2]
    nx=c(0,a,10,10.9,17,18.1,22,32,25,43,28,44.4,37,30.2,43,43.3,46,44,56,41,64,39,76,21,83,13,93,a)
    ny=c(0,d,7,76.75,18,62.68,25,64.5,30,66.2,38,63.15,43,64.7,50,65.6,63,63.4,80,74.5,86,76,93,d)
    fx=c(0,u,7,69.5,17,56,25,55.5,28,56.9,37,53.5,43,55.8,46,56.5,56,53.5,64,52.8,76,64,84,68.5,93,u)
    fy=c(0,v,7,73,17,62,25,64,30,65.8,38,63,43,64,50,65,63,63,80,74.5,86,76,93,v)
    ex,ey=b['nearArm'][0][:2]
    arm(b,'near',(c(0,ex,10,10.5,18,14,26,28.5,36,17,44,28,61,25,81,11,93,ex),
                  c(0,ey,11,57,19,64,27,71.5,38,67.7,45,70.6,61,68.3,78,59,93,ey)),(nx,ny))
    ex,ey=b['farArm'][0][:2]
    arm(b,'far',(c(0,ex,10,68,19,67,29,70,39,66,46,69.6,62,66,76,69,93,ex),
                 c(0,ey,12,65,20,68,29,72,39,67.4,46,70,62,67.2,81,62,93,ey)),(fx,fy))
    s['brace']=c(3,0,18,1,65,1,86,0)
    s['hit']=c(24,0,27,1,34,0,42,0,45,.78,52,0)
    return s,b

def draw_ready(ink,b,s):
    # The far palm turns toward the viewer, emerging over the bib.
    ink.draw_worker(b,s)
    a=s['brace']
    if a<=0:return
    x,y=b['farHand'][0]
    ex,ey=b['farArm'][0]
    # The wrist has to cross the bib before the fingers open.
    t=ease(a*1.5)
    px,py=mix(ex,x,t),mix(ey,y,t)
    ink.line(ink.INK,14*t,ex,ey,(px,py))
    ink.line('df854b',10.6*t,ex,ey,(px,py))
    ink.line('f79b58',3.5*t,ex-1.4,ey-2,(px,py-2))
    ink.move(x,y,11,a,a)
    ink.path('df854b',[-5,5,(-7,1,-7,-6,-5,-9),(-3,-11,0,-10,2,-8),
                      (6,-6,7,1,6,5),(5,9,-2,10,-5,5)],1.5)
    # Curled fingers, thenar pad and thumb wrapping the side of the fist.
    for i in range(3):
        ink.box('f5a05e',-5.3,-9.2+3.4*i,7.9+.57*i,4.55,2.07,1.03,'a95137')
        ink.line('ffcd86',1,-3.65,-8+3.4*i,(-1.43,-8+3.4*i))
    ink.path('ffad66',[.1,1,(-3.9,.3,-3.95,-2,-2.1,-3.95),(0,-6,2,-5.2,2.58,-4.2),
                      (5,-2,6.32,2,4,5.1),(2,6.3,-.5,5,-.8,3)],1.04,'914236')
    ink.line('ffdf9d',1.15,.03,-3,(1.41,-2.77,2.74,-.65,2.93,.51))
    ink.end()
    ink.arm(b,s,'near')
    f=s['hit']
    if f>0:
        ink.move(x-6,y+9,0,f,f)
        for rot in [-36,7,53]:
            ink.move(0,0,rot)
            ink.poly('ffb424',-1,1,(2,1),(3,8),(-1.1,9),sw=1.23)
            ink.line('fff290',1.26,0,3,(.6,5))
            ink.end()
        ink.end()

def impatient(home,i):
    def c(*p):return curve(i,*p)
    # A glance at the handle, lean, two toe taps with unequal timing. Heel stays put.
    rock=c(0,0,17,-.16,35,1,58,.88,73,1,92,-.11,106,0)
    tap=c(18,0,31,1,38,0,49,0,59,.78,64,0)
    s,b=stance(home,rock*1.28,c(0,0,16,1.3,31,-.3,39,1.8,53,.14,65,1.4,82,1,93,-.55,106,0),
               8*rock,c(0,0,26,1.15,39,1.4,52,.4,67,1.35,91,-.5,106,0),
               c(0,-3,14,0,35,6.7,44,4.7,64,3,75,-3,90,-5,106,-3),-.64*rock)
    s.update(look=c(0,0,6,.89,37,.77,44,.19,62,.83,71,-.27,85,-.17,106,0),
             brow=c(0,0,15,.6,31,-.73,54,-.18,67,-.7,78,1,97,0),
             blink=c(8,0,12,1,14,1,19,0,62,0,66,1,69,1,74,0),
             helmet=c(0,0,20,.45,35,0,40,.62,49,-.31,66,.51,73,0,96,.23,106,0))
    s['farRoll']=-13*tap
    theta=radians(s['farRoll'])
    dx=-8.85*(1-cos(theta))+6*sin(theta)
    dy=8.85*sin(theta)+6*(1-cos(theta))
    for name,p in [('Calf',1),('Boot',0),('Boot',1)]:joint(b,'far'+name,p,dx,dy)
    joint(b,'farBoot',1,12*(cos(theta)-1),12*sin(theta))
    for name,p in [('Thigh',1),('Calf',0)]:joint(b,'far'+name,p,1.2*tap,-1.4*tap)
    for name,p in [('Arm',1),('Hand',0),('Hand',1)]:joint(b,'near'+name,p,7*rock,-5.5*rock)
    return s,b

def sleepy(home,i):
    # This is a posture bank, not a timed loop. Both drifting off and the first
    # part of waking use it, so a visitor may interrupt on any half-closed eyelid.
    def c(*p):return curve(i,*p)
    f=i/60
    s,b=stance(home,-1.47*f,3.62*f,9.75*f,4.64*f,-3+24*f,.48*f)
    s.update(blink=c(0,0,17,.39,29,.91,35,1),brow=c(0,0,19,-.61,47,-.24,60,.18),
             look=c(0,0,20,.86,45,.64),helmet=.7*f)
    for k,sign in [('near',1),('far',-1)]:
        for name,p in [('Arm',1),('Hand',0),('Hand',1)]:joint(b,k+name,p,sign*4.5*f,1.65*f)
    return s,b

def startle(home,i):
    def c(*p):return curve(i,*p)
    # Up through the neutral pose, hands trail then brace, hat settles last.
    s,b=stance(home,c(0,0,7,-.5,17,.74,32,-.14,43,0),
               c(0,0,6,-.92,14,2.8,23,-.2,30,.45,43,0),
               c(0,0,7,-3.4,16,4.2,23,-1,43,0),
               c(0,0,6,-.63,15,1.42,23,-.12,43,0),
               c(0,-3,6,-9.5,16,2.12,23,-4,43,-3))
    s.update(helmet=c(0,0,6,.48,10,-1.62,16,1.3,23,-.38,31,.12,43,0),
             alert=c(0,0,6,.84,14,.81,26,0),blink=c(12,0,15,1,17,1,22,0),
             brow=c(0,0,4,1.4,14,.83,20,-.58,33,.33,43,0),look=c(0,0,4,-.27,11,-.23,21,.85,33,.45,43,0))
    for k,sign in [('near',-1),('far',1)]:
        f=c(0,0,9,1,17,.62,27,-.09,43,0)
        for name,p in [('Arm',1),('Hand',0),('Hand',1)]:
            joint(b,k+name,p,(1.6 if sign<0 else 12)*sign*f,-11*f)
        for name,p in [('Sleeve',1),('Arm',0)]:
            joint(b,k+name,p,sign*2.15*f,-5.81*f)
    return s,b

def nuzzle(home,i):
    # A second stroke: lean into it, linger for a beat, let the shoulders drop.
    def c(*p):return curve(i,*p)
    f=c(0,0,8,.3,19,1,32,.84,40,-.32,50,.05,62,0)
    s,b=stance(home,1.86*f,c(0,0,7,2.83,20,-.87,35,.44,43,1.75,53,-.33,62,0),
               c(0,0,7,2,18,5,34,3,44,-3,62,0),
               c(0,0,7,1.61,17,-.61,33,.45,43,.92,62,0),
               c(0,-3,7,1.8,20,-9.8,30,-7,40,1,50,-4,62,-3),.86*f)
    s.update(helmet=c(0,0,5,2,12,.17,20,.83,33,.3,44,.78,51,-.2,62,0),
             blink=c(0,0,5,1,32,1,39,0,44,0,47,1,49,1,54,0),
             brow=c(0,0,6,-.3,22,1,37,.76,53,.18,62,0),look=c(0,0,5,-.58,42,-.38,62,0),
             smile=c(2,0,14,1.12,42,1.07,56,0))
    for k,sign in [('near',-1),('far',1)]:
        for name,p in [('Arm',1),('Hand',0),('Hand',1)]:
            joint(b,k+name,p,-sign*6*f,-7.5*f)
        for name,p in [('Sleeve',1),('Arm',0)]:
            joint(b,k+name,p,sign*1.76*f,-3.3*f)
    return s,b

def draw_nap(ink,b,s):
    ink.draw_worker(b,s)
    lid=ease((s['blink']-.68)/.32)
    if lid<=0:return
    ink.move(*b['head'][0],s['pitch'])
    for x,y,w in [(18.55,.04,.8),(.25,1.36,1)]:
        ink.move(x,y,0,w,lid)
        ink.line('fda760',3.9,-7,0,(7,0))
        ink.line(ink.INK,1.52,-7,-.52,(-3,1.76,4,1.61,7,-.63))
        ink.end()
    ink.end()

def snore(ink):
    # Small two-tone pixel Z. Its rise and fade follow the actual time asleep.
    for color,stroke in [(ink.INK,3.6),('fff3b1',1.75)]:
        ink.line(color,stroke,2.4,2.3,(9.45,2.3),(2.4,9.44),(9.5,9.44))
