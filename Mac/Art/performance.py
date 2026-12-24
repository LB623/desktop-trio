"""Dali, counting beats in seconds. Orthographic stage uses points, positive Y down."""
from math import sin, cos, pi, radians, degrees, atan2, hypot, sqrt
from bisect import bisect_right

FPS, SECONDS = 60, 7.5
N = round(SECONDS*FPS)
FLOOR = 98
GRIP=(192,82.6)
def sat(x): return min(1,max(0,x))
def mix(a,b,f): return a+(b-a)*f
def ease(x):
    x=sat(x)
    return x*x*(3-2*x)
def curve(t, *keys):
    # Monotone Hermite tangents keep held contacts still without stopping at passing keys.
    n=len(keys)//2
    if t<=keys[0]: return keys[1]
    if t>=keys[-2]:return keys[-1]
    i=bisect_right(keys[::2],t)-1
    def slope(j):return (keys[2*j+3]-keys[2*j+1])/(keys[2*j+2]-keys[2*j])
    def tangent(j):
        if j<=0 or j>=n-1: return 0
        a,b=slope(j-1),slope(j)
        return 0 if a*b<=0 else 2*a*b/(a+b)
    a,x,b,y=keys[i*2:i*2+4]
    k=(t-a)/(b-a)
    return mix(x,y,ease(k))+(b-a)*k*(1-k)*((1-k)*tangent(i)-k*tangent(i+1))
def ik(root,tip,a,b,side):
    x,y=root[:2]
    vx,vy=tip[0]-x,tip[1]-y
    d=max(.01,hypot(vx,vy))
    reach=min(d,a+b-1.05)
    p=(reach**2+a*a-b*b)/(2*reach)
    h=sqrt(max(0,a*a-p*p))
    u=p/reach
    return x+vx*u-vy*h*side/d,y+vy*u+vx*h*side/d

# Strike time, ankle target. The last stride shortens as the body brakes.
STEPS=[(.51,.895,61),(.84,1.228,80),(1.175,1.578,100),(1.52,1.946,124),(1.894,2.31,146),(2.244,2.702,165.5)]
def step(t,side):
    x=25 if side==1 else 46
    y=FLOOR-(0 if side==1 else 1.3)
    for i,(a,b,end) in enumerate(STEPS):
        if side!=(-1 if i%2 else 1):continue
        if t<a-.065: break
        if t>=b+.078:
            x=end
            continue
        u=(t-a)/(b-a)
        # Roll around toe then heel. A swing travels from one pivot to the next.
        r=curve(u,-.14,0,.055,13,.26,27,.47,12,.72,-10,.93,-14,1,-9,1.185,0)
        ang=radians(r)
        pivot=curve(u,.26,13.4,.76,-8.85)
        v=curve(u,.0,0,.18,.076,.55,.58,.83,.95,1,1)
        lift=curve(u,0,0,.27,3.85,.54,6.85,.79,3.95,1,0)*(.82 if i in [0,5] else 1)
        floor_x=mix(x,end,v)+pivot
        # offset from rotating pivot to ankle, six points above the sole
        return (floor_x-pivot*cos(ang)+6*sin(ang), y-lift-pivot*sin(ang)-6*cos(ang), r, lift)
    return x,y-6,0,0

def pose(t):
    def c(*args):return curve(t,*args)
    breath=sin(2*pi*t/2.24)
    squat=c(2.84,0,3.02,.012,3.26,.32,3.57,1.05,3.76,.96,3.98,1,4.13,.88,4.42,1,4.82,.952,5.12,.98,5.65,.99,6.07,.95,6.5,1,7.48,.972)
    walk=c(.42,0,.78,1,2.26,1,2.775,0)
    sway=c(.32,0,.54,.55,.916,-.76,1.265,.92,1.626,-1,1.989,1,2.363,-.95,2.736,.61,2.956,-.09,3.08,0)
    passing=c(.51,0,.734,.83,.93,0,1.102,1,1.266,0,1.461,1,1.613,0,1.811,1,1.993,0,2.18,1,2.355,0,2.542,.84,2.75,0,2.977,.31,3.1,0)
    hx=c(.25,40,.4,39.2,.627,42.38,.895,53.5,1.228,70.5,1.578,90.1,1.946,112.13,2.31,135.8,2.54,149.15,2.702,156.35,2.865,157.55,3.04,156.9,3.24,154.5,3.62,152.8,3.91,153.32,4.18,152.45,4.5,153.1,5.12,152.8,6,153.3,6.5,152.88,7.5,153.3)
    hy=73.91+walk*1.31-3.05*passing+7.9*squat+c(.36,0,.545,1.66,.785,0,2.52,0,2.738,1.64,2.94,.29,3,0)
    lean=c(.31,0,.61,6.1,.92,4.7,1.5,5,2.11,4.6,2.53,.55,2.76,2.7,3.03,1.9,3.54,28,3.78,25.8,3.97,27,4.17,24.1,4.44,27.2,4.91,23,5.5,22.5,5.93,25.3,6.34,23.9,7.48,24.3)
    dyaw=c(.25,0,.86,1,2.18,1,2.8,.34,3.47,1.03,4,.97,4.8,.87,6.95,.89)
    # Pelvis, rib cage and head arrive on different beats.
    chest=(hx+22*sin(radians(lean))+sway*1.46,hy-22*cos(radians(lean))-.48*breath*(1-walk))
    lift=c(.33,0,.60,1,.82,-.3,1,0,2.36,0,2.762,1.25,2.987,.49,3.13,.36,3.56,1.06,3.81,-.36,4.08,.1,4.4,1.25,4.85,-1.05,5.22,-.25,5.68,0,6.15,-.4,7.25,.14)
    pitch=c(.25,-3,.47,5,.69,3,.89,.2,1.17,2.9,1.32,.18,1.52,3.8,1.72,.25,1.96,3.2,2.1,1.18,2.3,4.55,2.53,3.8,2.746,9.1,2.94,6.6,3.23,12,3.59,16,3.84,13,4.19,11,4.43,14.5,4.67,11.2,4.9,-3.4,5.16,-.9,5.57,-2,5.92,6.5,6.13,4,6.45,-2.7,6.7,-1.5,7.5,-2.6)
    head=(chest[0]+3.1+.5*walk+9.55*squat-sway*.73,chest[1]-21.74+lift+squat*3.02+.48*sin(t*17.38)*walk)
    reach=c(2.87,0,3.044,.067,3.287,.44,3.63,1)
    grip=c(3.55,0,3.722,1)
    look=c(.23,.0,.345,1,.725,.74,2,.65,2.48,1,3.91,.9,4.57,.84,4.675,-.16,5.72,-.12,5.82,.87,6.18,.84,6.29,-.33,7.5,-.06)
    alert=c(4.69,0,4.885,1,5.3,.83,5.58,0)
    mouth=c(3,.0,3.42,.0,3.61,.0,3.92,.0,4.14,1,4.35,.76,4.55,.0)
    brow=c(.28,0,.58,-.18,2.55,.0,3.28,-.2,3.76,.0,4.13,-.62,4.5,0,4.81,1,5.46,.82,5.87,-.18,6.34,.62,7.4,.33)
    blink=0
    for at in [.40,2.78,4.52,5.84,6.942]:
        blink=max(blink,c(at-.066,0,at-.014,1,at+.018,1,at+.098,0))
    helmet=c(.35,0,.62,1,.78,0,2.54,0,2.73,1.12,2.925,-.36,3.14,0,3.53,0,3.65,1.46,3.81,-.34,4,0,4.72,0,4.95,.92,5.17,0)+.46*walk*sin((t-1.005)*16.05)
    shapes=dict(lean=lean,pitch=pitch,turn=dyaw,look=look,brow=brow,blink=blink,grip=grip,reach=reach,
                helmet=helmet,alert=alert,mouth=mouth,sway=sway,squat=squat,passing=passing)
    bones={}
    def bone(name,start,end,depth,dd=0):
        bones[name]=[[start[0],start[1],depth],[end[0],end[1],depth+dd]]
    bone('spine',(hx,hy),chest,0)
    bone('head',head,(head[0]+21*sin(radians(pitch)),head[1]-21*cos(radians(pitch))),0)
    for side,k in [(1,'near'),(-1,'far')]:
        ax,ay,r,lift=step(t,side)
        shapes[k+'Roll']=r
        shapes[k+'Lift']=lift
        hip=(hx-side*(6.25-3.45*dyaw),hy-.3+side*.5)
        foot=(ax,ay)
        knee=ik(hip,foot,12.1,11.7,-1)
        knee=(knee[0]-(1-dyaw)*(2.85+side*2.3),knee[1])
        if side==1:
            knee=(knee[0]+2.78*squat, mix(knee[1],82.37,.97*ease(squat+.02)))
        knee=(knee[0],min(knee[1],86.0))
        bone(k+'Thigh',hip,knee,side*7,2*side)
        bone(k+'Calf',knee,foot,side*9)
        bone(k+'Boot',foot,(ax+12*cos(radians(r)),ay+12*sin(radians(r))),side*9)
        rv=reach if side==1 else c(2.796,0,3.045,.26,3.28,.54,3.555,1)
        rot=radians(lean)
        sx=chest[0]-side*(15.4-7.5*dyaw-3.6*squat)*cos(rot)
        sy=chest[1]-side*(.6+2.72*sway+1.65*squat)
        dx=-side*(10-7*dyaw)+side*15.55*sway
        if side==1:
            target=GRIP
            wx=mix(sx+dx,target[0],rv)+3.5*sin(pi*rv)
            wy=mix(sy+24.35-5.92*sway**2,target[1],rv)-11.9*sin(pi*rv)
        else:
            target=(199.05,80.75)
            wx=mix(sx+dx+2,target[0],rv)+1.32*sin(pi*rv)
            wy=mix(sy+23.65-6*sway**2,target[1],rv)-11.75*sin(pi*rv)-c(2.60,0,2.95,5.5,3.30,0)
        elbow=ik((sx,sy),(wx,wy),14.7,17.4,1)
        # A relaxed arm opens to the outside. A reach folds below the grip.
        elbow=(mix(sx+dx*.48-side*5.55,elbow[0],.45+.55*rv),mix(sy+12.33,elbow[1],.52+.48*rv))
        if side==-1: elbow=(mix(sx+6.4+dx*.45,elbow[0],rv),mix(sy+10.7,elbow[1],rv))
        bone(k+'Sleeve',(sx,sy),elbow,side*15,side*3)
        bone(k+'Arm',elbow,(wx,wy),side*18,side*2)
        bone(k+'Hand',(wx,wy),(wx+4,wy+4-4*rv),side*20)
    return shapes,bones

if __name__=='__main__':
    for i in range(0,N,15):
        p,b=pose(i/FPS)
        print(i,'root,ankles,hand,elbow,head',[tuple(round(v,1) for v in xy[:2]) for xy in (b['spine'][0],b['nearBoot'][0],b['farBoot'][0],b['nearHand'][0],b['nearArm'][0],b['head'][0])])
