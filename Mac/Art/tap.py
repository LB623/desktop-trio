"""Short one-shot reactions on Dali's home rig. Stage units are points."""
from math import cos, radians, sin
from performance import curve, ease


def _stance(home,hip,drop,lean,shrug,hx,hy,pitch):
    s=home[0].copy()
    b={name:[tuple(v[:2]) for v in pair] for name,pair in home[1].items()}
    s.update(lean=lean,pitch=pitch)
    sx=hip+22*sin(radians(lean))
    sy=drop+22*(1-cos(radians(lean)))
    x,y=b['spine'][0]
    b['spine']=[(x+hip,y+drop),(x+sx,y+sy-22)]
    x,y=b['head'][0]
    x+=hx
    y+=hy
    b['head']=[(x,y),(x+21*sin(radians(pitch)),y-21*cos(radians(pitch)))]
    for k,d in [('near',-1),('far',1)]:
        x,y=b[k+'Thigh'][0]
        b[k+'Thigh'][0]=(x+hip,y+drop)
        x,y=b[k+'Calf'][0]
        knee=(x+.48*hip+d*.68*drop,y-.14*drop)
        b[k+'Thigh'][1]=b[k+'Calf'][0]=knee
        x,y=b[k+'Sleeve'][0]
        b[k+'Sleeve'][0]=(x+sx-d*shrug*.64,y+sy+d*.17*lean-shrug)
    return s,b


def _arm(s,b,k,ex,ey,wx,wy,roll):
    x,y=b[k+'Arm'][0]
    b[k+'Sleeve'][1]=b[k+'Arm'][0]=(x+ex,y+ey)
    x,y=b[k+'Hand'][0]
    x+=wx
    y+=wy
    a=radians(roll)
    b[k+'Arm'][1]=b[k+'Hand'][0]=(x,y)
    b[k+'Hand'][1]=(x+4*(cos(a)-sin(a)),y+4*(sin(a)+cos(a)))
    s[k+'Wrist']=roll


def _head(home,i):
    def c(*keys):return curve(i,*keys)
    # The brim yields first. The eyes reopen and look up before the chin rises.
    press=c(0,0,2,.49,6,1,13,-.16,18,.08,23,0)
    nod=c(0,0,1,.22,4,1,6,.95,12,-.17,18,.07,23,0)
    s,b=_stance(home,-1.1*press,3.62*press,4.66*press,1.38*nod,
                .52*nod-.57*press-c(6,0,12,.68,18,0),6.46*nod,-3+11.2*nod)
    s.update(helmet=c(0,0,2,1.93,5,.54,8,-.62,12,.48,17,-.21,23,0),
             blink=c(0,0,1,.34,3,1,5,1,10,0),
             look=c(0,0,3,.49,8,-.51,13,-.36,23,0),
             alert=c(0,0,5,-2.15,11,-4.75,18,-1.23,23,0),
             brow=c(0,0,4,-.64,10,1.09,15,.78,23,0),sway=-.37*press)
    brace=c(0,0,3,.64,7,1,14,-.09,19,.07,23,0)
    _arm(s,b,'near',-1.39*press,1.76*press,3.19*brace,1.72*press-.86*brace,-14*brace)
    _arm(s,b,'far',-.39*press,2.21*press,-2.63*brace,1.97*press,8*brace)
    return s,b


def _body(home,i):
    def c(*keys):return curve(i,*keys)
    # Brace around the ribs, then square the shoulders and set the fists.
    pull=c(0,0,1,.28,4,1,8,.19,12,-.21,19,.08,25,0)
    chest=c(3,0,8,.72,11,1,15,.81,22,-.06,25,0)
    fist=c(0,0,2,.42,6,1,10,.77,14,.64,20,.12,23,-.03,25,0)
    s,b=_stance(home,-2.68*pull+1.18*chest,2.68*pull-1.32*chest,
                4.73*pull-6.78*chest,3.03*pull-.81*chest,
                -2.19*pull-1.72*chest,3.56*pull-.45*chest,-3+7.59*pull-3.47*chest)
    s.update(turn=-.34*pull+.19*chest,sway=.61*fist-.94*chest,
             grip=c(0,0,3,.76,6,1,15,.75,23,0),
             helmet=c(0,0,3,-.44,7,.64,13,-.33,19,.14,25,0),
             look=c(0,0,3,.87,6,.79,12,.04,25,0),
             alert=c(0,0,4,-7.1,7,-6.57,14,-.74,25,0),
             brow=c(0,0,3,.71,6,.54,11,-.76,16,-.51,25,0),
             blink=c(0,0,2,.67,5,0),smile=.89*chest)
    _arm(s,b,'near',4.71*fist-3.29*chest,1.39*pull-1.24*chest,
         16.14*fist-3.17*chest,-10.21*fist-2.41*chest,-63*fist-11*chest)
    _arm(s,b,'far',-4.24*fist+.32*chest,-.97*pull-1.13*chest,
         -7.64*fist-.89*chest,-5.7*fist-1.13*chest,29*fist)
    return s,b


def _boot(home,i,far=False):
    def c(*keys):return curve(i,*keys)
    # Put the weight on the supporting leg. The tapped boot rolls up on its
    # heel, then meets the floor on the toe before the knee takes the landing.
    weight=c(0,0,2,.36,5,1,11,.89,15,.31,19,-.12,25,0)
    glance=c(0,0,2,.41,6,1,12,.92,16,.63,22,-.08,25,0)
    catch=c(12,0,16,1,21,-.15,25,0)
    dip=c(0,0,2,1.91,6,-.71,12,.3,16,2.55,21,-.32,25,0)
    side=1 if far else -1
    k='far' if far else 'near'
    s,b=_stance(home,-side*4.16*weight,dip,side*(8.14*weight-3.18*catch),1.24*weight,
                (-.46 if far else -2.94)*glance-c(16,0,22,.82,25,0),
                3.28*glance+1.59*catch,-3+14.23*glance)
    s.update(sway=side*.84*weight,turn=side*.67*glance,
             look=c(0,0,2,.87,5,1.06,14,.96,20,-.18,25,0),
             alert=0 if far else c(0,0,2,-7.11,5,-10.82,14,-10.25,21,-.51,25,0),
             brow=c(0,0,3,1,7,.46,13,-.49,18,.13,25,0),
             blink=c(12,0,15,.83,16,.78,19,0),
             helmet=c(0,0,3,.42,6,-.37,13,-.18,16,.71,21,-.23,25,0))
    lift=c(1,0,3,4.58,6,8.86,10,7.24,13,2.61,14,0)
    roll=c(0,0,1,-4.24,4,-13.25,7,-8.18,12,5.38,14,4.08,16,0)
    a=radians(roll)
    pivot=-9 if roll<0 else 14
    dx=pivot*(1-cos(a))+6*sin(a)+(.93 if far else -.48)*lift
    dy=6*(1-cos(a))-pivot*sin(a)-lift
    x,y=b[k+'Boot'][0]
    x+=dx
    y+=dy
    b[k+'Boot']=[(x,y),(x+12*cos(a),y+12*sin(a))]
    b[k+'Calf'][1]=(x,y)
    x,y=b[k+'Calf'][0]
    b[k+'Thigh'][1]=b[k+'Calf'][0]=(x+.38*dx,y+.79*dy)
    s[k+'Roll']=roll
    s[k+'Lift']=lift
    arms=c(0,0,3,.54,7,1,12,.82,16,.47,21,-.09,25,0)
    if far:
        _arm(s,b,'near',-1.38*arms,-1.27*arms+.65*dip,1.74*arms,-4.37*arms+.7*dip,-21*arms)
        _arm(s,b,'far',-.81*arms,-3.22*arms+.58*dip,-1.91*arms,-9.89*arms+.47*dip,22*arms)
    else:
        _arm(s,b,'near',.13*arms,-1.64*arms+.65*dip,6.39*arms,-8.65*arms+.7*dip,-32*arms)
        _arm(s,b,'far',-.48*arms,.48*arms+.58*dip,-.78*arms,-2.18*arms+.47*dip,14*arms)
    return s,b


def _far_boot(home,i):
    return _boot(home,i,far=True)


def _draw(p,s,b):
    p.oval('36201831',b['spine'][0][0]+1,97,30,3.6)
    for k in ('far','near'):
        a=round(88*(1-ease(s[k+'Lift']/5)))
        if a:p.oval('%02x201831'%a,b[k+'Boot'][0][0]+1,98-(k=='far'),13,1.57)
    p.arm(b,dict(s,sway=s['farWrist']/5),'far')
    p.leg(b,s,'far')
    p.leg(b,s,'near')
    p.body(b,s)
    p.arm(b,dict(s,sway=s['nearWrist']/5),'near')
    p.face(b['head'][0],s)


def clips(home,ink):
    out={}
    for name,pose,count in [('tapHead',_head,24),('tapBody',_body,26),
                            ('tapBoot',_boot,26),('tapFarBoot',_far_boot,26)]:
        frames=[]
        for i in range(count):
            s,b=pose(home,i)
            tile=ink.render(128,-12,lambda:_draw(ink,s,b))
            joints=[[round(2*v,3) for v in b[k][0]] for k in ('nearBoot','farBoot','nearHand','farHand')]
            frames.append((tile,joints))
        out[name]=frames
    return out
