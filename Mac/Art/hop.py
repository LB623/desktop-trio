"""Dali clears a path for his crate. The scene moves the root only from 6 to 22."""
from math import cos, radians, sin
from performance import curve, ease


def _leg(b,s,k,i,leading,forward,hip,drop):
    # The leading shoe leaves first and takes the landing. Roll about the
    # actual outsole edge so the last toe and first heel cannot skate.
    start,end=(5,22) if leading else (6,23)
    t=min(1,max(0,(i-start)/(end-start)))
    arc=4*t*(1-t)
    if forward:
        roll=curve(i,start-2,0,start+2,8 if leading else 14,15,-7 if leading else 5,
                   end,-5 if leading else 0,24,0)
    else:
        roll=curve(i,start-2,0,start+2,-7 if leading else -11,15,7 if leading else -3,
                   end,5 if leading else 0,24,0)
    a=radians(roll)
    pivot=14 if roll>0 else -9
    lift=(9.04 if leading else 10.45)*arc+1.91*(1-(1-arc)**5)
    # Split the legs mid-flight, then draw the trailing foot back under the belt.
    spread=(5.8 if leading else -5.35)*arc*(1 if forward else -1)
    dx=spread+pivot*(1-cos(a))+6*sin(a)
    dy=6*(1-cos(a))-pivot*sin(a)-lift
    s[k+'Roll']=roll
    s[k+'Lift']=lift
    x,y=b[k+'Boot'][0]
    x+=dx
    y+=dy
    b[k+'Boot']=[(x,y),(x+12*cos(a),y+12*sin(a))]
    b[k+'Calf'][1]=(x,y)
    x,y=b[k+'Thigh'][0]
    b[k+'Thigh'][0]=(x+hip,y+drop)
    x,y=b[k+'Thigh'][1]
    side=1 if k=='far' else -1
    x+=.59*hip+spread*.62+side*.65*max(0,drop)+2.33*arc
    y+=.7*dy+.27*min(0,drop)-.17*max(0,drop)
    b[k+'Thigh'][1]=b[k+'Calf'][0]=(x,y)


def _pose(home,i,forward):
    def c(*keys):return curve(i,*keys)
    s=home[0].copy()
    b={name:[tuple(v[:2]) for v in pair] for name,pair in home[1].items()}
    sign=1 if forward else -1
    # Load, extend, tuck and absorb. The head settles one beat after the belt.
    hip=sign*c(0,0,3,-2.31,7,1.65,11,2.22,19,-1.35,22,-1.12,25,1.17,30,0)
    drop=c(0,0,3,4.97,6,.45,10,-4.57,14,-6.23,18,-4.91,22,.58,24,4.56,29,-.16,30,0)
    lean=sign*c(0,0,4,6.56,10,2.75,17,-3.36,21,-2.21,25,3.36,30,0)
    x,y=b['spine'][0]
    shoulder=hip+22*sin(radians(lean))
    sy=drop+22*(1-cos(radians(lean)))
    b['spine']=[(x+hip,y+drop),(x+shoulder,y+sy-22)]
    if forward:
        hx=c(0,0,3,-1.64,8,-.22,15,-.96,21,-2.86,25,.74,30,0)
        pitch=c(0,-3,4,6.83,11,-2.89,20,2.85,25,7.96,30,-3)
    else:
        hx=c(0,0,3,.4,9,-4.71,16,-2.24,21,.18,25,-3.32,30,0)
        pitch=c(0,-3,3,2.4,10,-7.33,19,-1.23,25,4.72,30,-3)
    hy=c(0,0,4,6.12,7,1.49,13,-1.32,17,-1.13,22,1.35,25,5.76,29,-.21,30,0)
    x,y=b['head'][0]
    x+=hx
    y+=hy
    b['head']=[(x,y),(x+21*sin(radians(pitch)),y-21*cos(radians(pitch)))]
    s.update(lean=lean,pitch=pitch,helmet=c(0,0,3,-.46,6,.87,12,-.13,21,-.52,25,.89,29,-.24,30,0),
             turn=sign*c(0,0,5,.14,12,-.32,19,-.18,25,.12,30,0),
             sway=sign*c(0,0,4,-.62,12,.59,22,-.26,30,0),
             look=c(0,0,3,.76,10,.28,18,.84,23,.87,30,0),
             alert=0 if forward else c(0,0,4,-9.8,16,-10.46,22,-8.65,29,0),
             brow=c(0,0,4,-.59,10,.54,18,.25,24,-.48,30,0),
             blink=c(20,0,23,.93,24,1,28,0))
    _leg(b,s,'near',i,not forward,forward,hip,drop)
    _leg(b,s,'far',i,forward,forward,hip,drop)

    # The near fist drives the forward jump. On the back hop it recoils
    # against the chest late, as the heels return to the floor.
    if forward:
        drive=c(0,0,4,-.17,9,.63,13,1,19,.73,24,.21,27,-.08,30,0)
        bend=c(0,0,4,.12,11,1,17,.83,24,.15,30,0)
    else:
        drive=c(0,0,4,.46,10,.06,14,-.12,21,.65,24,.54,30,0)
        bend=c(0,0,4,.44,10,.28,15,.35,21,.81,25,.35,30,0)
    for k,side in [('near',-1),('far',1)]:
        ax,ay=b[k+'Sleeve'][0]
        ex,ey=b[k+'Arm'][0]
        wx,wy=b[k+'Hand'][0]
        a=(ax+shoulder,ay+sy+side*.2*lean)
        if k=='near':
            e=(ex+9.58*drive+.43*shoulder,ey+.82*sy+2.82*bend)
            w=(wx+21.92*drive+.35*hip,wy+.84*sy-8.04*bend)
            roll=-54*bend+11*drive
        else:
            e=(ex-5.32*drive+.38*shoulder,ey+.81*sy-.6*bend)
            w=(wx-10.34*drive-.74*bend,wy+.72*sy-3.18*bend)
            roll=19*drive
        b[k+'Sleeve']=[a,e]
        b[k+'Arm']=[e,w]
        b[k+'Hand']=[w,(w[0]+4,w[1]+4)]
        s[k+'Wrist']=roll
    return s,b


def _draw(p,s,b):
    lift=(s['farLift']+s['nearLift'])/2
    f=ease(lift/10)
    # Keep the cast shadow on the floor, isolated from both moving soles.
    p.oval('%02x201831'%round(54-12*f),b['spine'][0][0]+1,97+1.2*ease(lift/4),
           30-5.38*f,3.6-2.19*ease(lift/4))
    for k in ('far','near'):
        a=88*(1-ease(s[k+'Lift']/3))
        if a>0:
            p.oval('%02x201831'%round(a),b[k+'Boot'][0][0]+1,98-(k=='far'),13,1.57)
    p.arm(b,dict(s,sway=s['farWrist']/5),'far')
    p.leg(b,s,'far')
    p.leg(b,s,'near')
    p.body(b,s)
    p.arm(b,dict(s,sway=s['nearWrist']/5),'near')
    p.face(b['head'][0],s)


def frames(home,ink,forward):
    out=[]
    for i in range(31):
        s,b=_pose(home,i,forward)
        tile=ink.render(128,-12,lambda:_draw(ink,s,b))
        anchors=[[round(2*v,3) for v in b[k][0]] for k in ('nearBoot','farBoot','nearHand','farHand')]
        out.append((tile,anchors))
    return out
