"""Independent gestures and the passenger. Units are desktop points, Y down.

The casting code has already installed the requested character's inks. Front/back
changes happen at the apexes while the boots are clear of the crate. The crate
and both carriers use the very same integer lift samples as the seat socket.
"""
import json
import math
from PIL import Image, ImageChops
import actions
import ink as p
import tap
from performance import curve, ease, mix, sin, cos, radians, pi

_bake = json.loads((actions.base/'bake.json').read_text())
HOME, BRACED = _bake[0], _bake[312]
BRACED[0]['alert'] = 0
del _bake
LENGTH = dict(yawn=121, watch=115, tea=45, wait=72, ride=169)


def rise(i):
    return round(curve(i, 40,28, 45,16, 52,24, 58,21, 62,22,
                       110,22, 116,18, 125,28, 135,28))


def _gesture(i, watch):
    def c(*keys):
        return curve(i,*keys)

    if watch:
        # Eyes break left before the chest follows, pause, then scan back.
        peer=c(0,0, 7,-.14, 24,.93, 30,1, 41,.96, 58,1.18, 70,1.09, 89,.51, 100,-.13, 114,0)
        dip=c(2,0, 8,1, 25,.21, 33,.48, 51,.26, 64,.46, 77,.38, 95,.7, 105,-.08, 114,0)
        hand=c(6,0, 14,.32, 26,1, 79,1, 90,.5, 100,0)
        open_hand=c(13,0, 24,1, 80,1, 92,0)
        over=c(10,0, 17,1, 89,1, 97,0)
        focus=c(2,0, 6,-7.1, 13,-7.1, 19,-.4, 36,-.5, 42,-8.8, 52,-8.5, 61,-.7,
                73,-.8, 79,-8.1, 88,-8.3, 96,0)
        pitch=c(0,-3, 8,4, 27,-6, 34,-4, 42,-5, 59,1, 68,-1, 79,-.3, 95,4, 104,-4.3, 114,-3)
        s,b=tap._stance(HOME,-2.2*peer,2.63*dip,10*peer,.7*hand,6.3*peer,
                         2.9*dip+.43*peer,pitch)
        s.update(look=c(0,0, 6,.42, 22,-.2, 43,.44, 57,.48, 75,.05, 85,.63, 109,0),
                 alert=focus, brow=c(0,0, 6,.91, 23,-.4, 41,.86, 62,-.72, 78,.59, 98,0),
                 blink=c(7,0, 10,1, 11,1, 16,0, 48,0, 51,1, 52,1, 57,0, 95,0, 99,1, 105,0),
                 helmet=c(0,0, 9,.92, 16,-.41, 29,.11, 40,0, 64,.53, 81,0, 95,.8, 100,-.27, 110,0),
                 turn=.35*peer)
        # Socket is relative to the visor; the fingers lie along its edge.
        ex=c(5,0, 13,-2.76, 24,5.35, 37,6.45, 58,7.14, 78,6.98, 89,-2.78, 101,0)
        ey=c(6,0, 15,-4.1, 26,-21.2, 55,-20.2, 79,-21.3, 94,-1.1, 104,.81, 114,0)
        wx,wy=-11.86,-2.81+s['helmet']
        roll=c(8,0, 16,-61, 26,-114, 77,-114, 94,-33, 101,8, 111,0)
        tap._arm(s,b,'far',2.4*peer,1.95*dip,1.56*peer,1.64*dip-4.8*hand,20*hand)
    else:
        # An involuntary second breath interrupts the end of the yawn.
        breath=c(0,0, 15,-.25, 38,.91, 49,1, 58,.94, 71,.33, 81,.55, 95,-.32, 107,.09, 120,0)
        dip=c(0,0, 14,.85, 31,.13, 46,-.27, 59,-.13, 71,.28, 82,-.03, 96,1.1, 107,-.07, 120,0)
        hand=c(12,0, 22,.35, 35,1, 82,1, 98,.42, 108,0)
        open_hand=c(17,0, 32,1, 84,1, 102,0)
        over=c(15,0, 25,1, 94,1, 104,0)
        pitch=c(0,-3, 15,5.52, 26,-1.12, 47,-14, 58,-13.2, 72,-4.2, 80,-8.2, 95,6.9, 109,-4.2, 120,-3)
        s,b=tap._stance(HOME,1.57*breath,2.6*dip,-7.42*breath,1.43*breath,
                         -3.89*breath,3.59*dip-.34*breath,pitch)
        s.update(yawn=c(9,0, 26,.46, 40,.97, 51,1, 57,.93, 73,.3, 79,.49, 93,0),
                 blink=c(0,0, 10,.36, 21,.49, 34,1, 84,1, 96,.42, 99,1, 105,0),
                 brow=c(0,0, 19,-.2, 35,.66, 53,1.26, 77,.85, 96,-.61, 112,0),
                 helmet=c(0,0, 16,.72, 31,-.12, 50,-.33, 85,.19, 96,1.18, 102,-.39, 116,0),
                 look=c(0,0, 13,.77, 27,.41, 96,.74, 110,0))
        ex=c(9,0, 16,-1.4, 28,9.7, 42,15.23, 64,15.71, 81,16.1, 91,12.2, 107,-1.3, 118,0)
        ey=c(10,0, 20,3.18, 38,-3.8, 54,-4.24, 75,-1.4, 88,1.22, 98,4.24, 110,-.72, 120,0)
        wx,wy=4.72,24.64-.52*s['yawn']
        roll=c(12,0, 23,-49, 37,-103, 58,-109, 82,-102, 101,-19, 109,5, 119,0)
        tap._arm(s,b,'far',3.64*breath,2.26*dip,3.8*breath,2.71*dip-4.4*breath,33*breath)

    angle=radians(pitch)
    hx,hy=b['head'][0]
    # A low arc across the chest keeps the knuckles off the chin on the way in.
    dx=hx+wx*cos(angle)-wy*sin(angle)-HOME[1]['nearHand'][0][0]
    dy=hy+wx*sin(angle)+wy*cos(angle)-HOME[1]['nearHand'][0][1]
    side=-6.1 if watch else -2.4
    tap._arm(s,b,'near',ex,ey,dx*hand+side*sin(pi*hand),dy*hand+4.1*sin(pi*hand),roll)
    s.update(over=over,openHand=open_hand,watch=watch)
    return s,b


def _raised_hand(s,b):
    if s['over']<=0:
        return
    e=b['nearArm'][0]
    w=b['nearHand'][0]
    length=math.dist(e,w)
    p.ctx.saveLayerAlpha(None,round(255*s['over']))
    p.move(*e,p.link(e,w))
    p.path(p.SKIN,[-7.4,0,(-7.75,.4*length,-6.25,length,-5.61,length+.51),
                   (5.7,length),(7.5,.51*length,7.36,0),(6.9,-9.8,-7.1,-9.4,-7.4,0)],1.72)
    p.line('e68645',1.85,-5.35,-.3,(-6.7,.54*length,-4.56,length-.7))
    p.line('ffcc86',2.35,4.27,-1,(5.16,.47*length,3.59,length-1))
    p.end()
    # Open the palm into a sunshade, or a small fan of fingers over the mouth.
    f=s['openHand']
    angle=(-20 if s['watch'] else -30)+s['pitch']*.8
    p.move(*w,angle,1,.76 if s['watch'] else .96)
    p.oval(p.SKIN,0,.25,7.1,7.51,1.48)
    p.oval('ffca80',1.4,-2.42,5.28,3.25)
    for j in (1,0,-1):
        p.move(2,j*3.28,j*5.19*(1-f))
        tip=6+(8.5 if s['watch'] else 4.4)*f-1.73*abs(j)*f
        p.box('da703d',-1.78,-2.29,tip+1.78,4.58,2.18,1.2)
        p.box(p.SKIN,-2.72,-1.81,tip+2.14,3.18,1.47)
        p.line('ffdc9c',.85,tip-3.66,-.94,(tip-1.48,-.82))
        p.end()
    p.oval(p.SKIN,0,0,3.76,4.6)
    p.line('bb5d3b',.83,2.18,2.33,(.2,2.7,.29,4.16))
    p.end()
    p.ctx.restore()


def _seat(i):
    # Ballistic root between push-off and first contact. On the box the
    # underside of the trousers follows its surface, including its rebound.
    if i < 14:
        return curve(i,0,73.91, 7,81.8, 10,81.15, 13,75.2, 14,69.62)
    if i < 40:
        t=i-14
        return mix(69.62,42.62,t/26)-.207*t*(26-t)
    if i <= 116:
        return 56.62-.5*rise(i)
    if i < 149:
        t=i-116
        return mix(47.62,71.89,t/33)-.165*t*(33-t)
    return curve(i,149,71.89, 151,79.12, 154,81.32, 162,73.21, 168,73.91)


def _shoes(s,b,i,seat):
    # The boot toes leave last and the heel leads the way back. The two
    # ankles swing out of phase while sitting, hinged about separate knees.
    h=_seat(i)
    for k,d in [('near',-1),('far',1)]:
        e=1 if d==1 else 0
        def c(*keys):
            return curve(i,*keys)
        up=c(14,0, 20,1, 140,1, 149,0)
        tuck=c(15,0, 23,.92, 29,1, 39,.17, 46,0, 115,0, 126,1, 133,.91, 146,0)
        roll=c(9,0, 14,9+3*e, 20,14+7*e, 30,-23+8*e, 41,-4,
               110,-4, 119,-11, 129,13-4*e, 141,11, 149,-4, 153,0)
        swing=sin((i-39)*.152+e*2.52)*seat
        roll+=swing*18-12.7*seat
        a=radians(roll)
        pivot=14 if roll>0 else -9
        x0,y0=HOME[1][k+'Boot'][0][:2]
        # At floor contact rotate the ankle about the grounded outsole corner.
        px=pivot*(1-cos(a))+6*sin(a)
        py=6*(1-cos(a))-pivot*sin(a)
        floor=curve(i,14,0, 15,-1.85, 19,-16, 143,-19, 148,-2.72, 149,0)
        x=mix(x0+px, x0+d*2.61+6.4*tuck+(17.66-5.69*e)*seat+4.36*swing,up)
        y=mix(y0+py+floor, h+16.34-7.7*tuck-1.76*e-3.61*seat-1.71*swing*swing,up)
        b[k+'Boot']=[(x,y),(x+12*cos(a),y+12*sin(a))]
        b[k+'Calf'][1]=(x,y)
        kx,ky=HOME[1][k+'Thigh'][1][:2]
        xk=mix(kx+.38*(x-x0)+d*max(0,h-73.91)*.79, x+2.41-swing*4.21-3.66*seat, up)
        yk=mix(ky-.28*max(0,h-73.91)+.41*floor, h+5.91-5.9*tuck-1.9*e-8.65*seat, up)
        b[k+'Thigh'][1]=b[k+'Calf'][0]=(xk,yk)
        s[k+'Roll']=roll
        s[k+'Lift']=max(0,y0-y)


def _passenger(clip,i):
    # Tea enters from the belt under the top edge of the crate. Preserve the
    # last grip and all its joint positions at both ends of the ride.
    wait=i if clip=='wait' else 0
    t=i if clip=='tea' else 44
    i=i if clip=='ride' else 0
    def c(*keys):
        return curve(i,*keys)
    took=curve(t,1,0, 12,.11, 32,1, 38,.96, 44,1)
    shift=curve(t,0,0, 11,1.86, 26,-1.22, 44,0)
    seat=c(23,0, 36,.93, 43,1, 109,1, 127,0)
    sip=c(61,0, 77,1, 91,1, 106,0)
    slouch=c(27,0, 40,.35, 57,.96, 74,.61, 94,.89, 103,1, 116,0)
    h=_seat(i)
    dy=h-73.91
    inhale=curve(wait,0,0, 22,.89, 41,1, 64,-.03, 71,0)
    glance=curve(wait,0,0, 8,.03, 16,1, 35,1, 42,.83, 48,.16, 54,0)
    elbow_room=c(12,0, 26,1, 122,1, 145,0)
    breath=sin(t*pi/44)*.3 if clip=='tea' else 0
    squash=c(0,0, 10,.88, 15,-.65, 24,.29, 37,-.26, 45,1, 56,-.2, 64,.14,
             79,0, 92,-.19, 101,.08, 113,.77, 119,-.35, 131,.32,
             145,-.27, 151,.94, 156,.38, 162,-.13, 168,0)
    lean=-2.5*took+1.4*shift+c(0,0, 8,6.19, 14,-3.44, 27,-4, 45,3.72,
             61,0, 103,-1, 115,10, 127,4.52, 141,-1.82, 153,10.8, 161,-1.8, 168,0)-16.92*slouch
    hip=-1.94*took+shift+.13*lean+.86*seat+1.55*slouch-1.52*elbow_room
    pitch=-3+1.68*shift+4.8*took+1.52*inhale-3.44*glance+c(0,0, 9,7, 19,-7, 33,3.64, 39,.71,
             46,10.74, 57,-8.54, 67,2, 81,-7, 91,-10, 105,-4, 115,6,
             123,-5.4, 135,1.6, 146,5, 155,10, 162,-1.91, 168,0)
    s,b=tap._stance(HOME,hip,dy+shift,lean,1.3*squash,
                    hip+.53*lean-1.91*slouch-.9*sip-.92*glance,dy+shift*1.36+breath+3.88*squash+6.61*slouch-.92*inhale,pitch)
    s.update(look=curve(t,0,0, 8,.92, 33,.75, 44,.49)+c(0,0, 8,.41, 17,-.75, 31,.27,
             42,.46, 60,-.61, 75,.44, 91,.49, 104,-.42, 128,.32, 144,.48, 168,0),
             blink=curve(t,6,0, 9,1, 12,1, 17,0)+c(8,0, 12,.78, 18,0, 38,0, 43,1, 46,1,
             53,0, 72,0, 80,1, 93,1, 98,.27, 105,0, 145,0, 150,1, 153,1, 159,0),
             helmet=curve(t,0,0, 14,.61, 20,-.47, 26,.1, 44,0)+c(0,0, 9,.94, 14,1.5,
             22,-1, 35,-.27, 39,-.92, 45,2.13, 53,-.53, 61,0, 83,.4, 112,.72,
             119,1.42, 125,-.26, 146,-1.17, 154,1.96, 161,-.37, 168,0),
             smile=c(0,0, 28,.22, 53,.97, 74,0, 95,0, 107,1, 126,.37, 152,0),
             alert=c(0,0, 8,-5.21, 14,-4.4, 24,0, 50,-.42, 54,-8, 62,-8, 68,-1.74, 93,-1.54,
             100,-9.04, 112,-8.13, 118,-1.38, 130,-5.34, 146,-1.21, 168,0),
             brow=.22*took-.59*squash+.61*slouch+.6*glance)
    s['alert']-=9.4*glance
    s['blink']+=curve(wait,19,0, 23,1, 25,1, 30,0)
    s['look']-=.48*glance
    _shoes(s,b,i,seat)
    # Reach around the helmet to recline, while the supporting elbow presses
    # into the lid. On take-off this arm swings free to counter the legs.
    relax=c(38,0, 55,1, 95,1, 112,0)
    spread=c(0,0, 9,.3, 16,-.23, 29,1, 41,.11, 51,0, 107,0, 125,.91, 142,.22, 153,.12, 168,0)
    tap._arm(s,b,'near',-1.62*relax-4.28*spread+3.59*squash+2.42*seat,
             dy+shift+5.77*relax-7.6*spread+1.14*squash, -2.14*relax-9.55*spread+3.94*squash+2.36*seat,
             dy+shift-29.38*relax-17.1*spread-3.29*seat-2.82*squash,
             -128*relax+23*spread)
    # Far hand and cup tilt about the handle, with a delayed correction on
    # impact. The lip follows the mouth socket throughout the sip.
    twist=c(0,0, 10,-5, 18,11, 29,-6, 38,-3, 45,11, 51,-7, 58,0,
            81,-19, 92,-23, 103,2, 111,0, 119,9, 132,-6, 144,3, 155,9, 161,-4, 168,0)
    dx=-.29*took+.4*shift+.29*squash+.61*slouch+1.25*elbow_room+.18*inhale
    wy=dy+shift-21.94*took-1.21*spread-1.7*seat+1.43*squash-.87*inhale
    draw=c(21,0, 38,.92, 53,.77, 68,.69, 82,1, 94,1, 112,.88, 133,0)
    hx,hy=b['head'][0]
    a=radians(pitch)
    lip=(hx+12*cos(a)-14*sin(a),hy+12*sin(a)+14*cos(a))
    angle=radians(twist)
    dx=mix(dx,lip[0]+12*cos(angle)-4.29*sin(angle)-67.4,sip)
    wy=mix(wy,lip[1]+12*sin(angle)+4.29*cos(angle)-76.16,sip)
    tap._arm(s,b,'far',-1.48*took-3.23*sip-1.64*slouch+1.28*shift,
             dy+shift-1.45*took-2.29*draw-1.04*sip+.61*squash,dx,wy,twist-22*took)
    s.update(twist=twist,showCup=ease((t-6)/14),steam=t/60+(i%168)/56+(wait%71)*1.5/71,seat=seat,sip=sip)
    return s,b


def _tea(s,b):
    x,y=b['farHand'][0]
    p.move(x,y,s['twist'],s['showCup'],s['showCup'])
    p.move(-12,0)
    # Enamel cup with a rolled brass rim, ochre tea and the dark blue band.
    p.path('c4a67f',[6,-3,(16,-6,16,5,6,3),(6,1),(12,2,12,-2,6,-1)],1.22)
    p.path('ccbfa6',[-8.82,-4.7,(-8.61,2.86,-6,5.6,-2.65,5.6),(3.1,5.6),
                      (7.15,5.57,8.53,2.42,8.82,-4.8)],1.6)
    p.path('fff4db',[-7.71,-4.21,(-7.35,.91,-7.65,3.61,-.31,3.78),(4.1,3.83,6.78,2,7.22,-4.1)])
    p.line('34507a',1.6,-7.35,.36,(-2,2.17,3.14,2,7.42,.47))
    p.line('fffdf4',1.87,-5.5,-1.59,(-4.4,1.37))
    p.oval('fed179',0,-4.35,9.12,2.98,1.29)
    p.oval('a45027',0,-4.05,7.36,1.74)
    p.oval('e88524',1,-3.91,4.86,1.32)
    p.box('ffe59b',-4.96,-4.58,2.86,1.06,.46)
    p.end()
    p.end()
    x-=12*cos(radians(s['twist']))
    y-=12*sin(radians(s['twist']))
    t=s['steam']
    for j in range(2):
        u=(t*4/3+j*.47)%1
        f=sin(u*pi)*s['showCup']*(1-.96*s['sip'])
        if f<.02:
            continue
        p.move(x+2.36+3.9*j+1.12*sin(8*u)+u*10.76, y-9-7.17*u,5*j)
        p.line('%02x38263b'%int(184*f),3.76,-.45,0,(-3,-3,2.9,-3.85,.46,-6.64))
        p.line('%02xfff7d7'%int(255*f),1.77,-.45,0,(-3,-3,2.9,-3.85,.46,-6.64))
        p.end()


def _body(s,b):
    p.arm(b,dict(s,sway=s['farWrist']/5),'far')
    p.leg(b,s,'far')
    p.leg(b,s,'near')
    p.body(b,s)
    # Fold each knee in front of the belt instead of flattening both
    # legs into a standing silhouette when the seat becomes load-bearing.
    seat=s.get('seat',0)
    if seat>.07:
        p.ctx.saveLayerAlpha(None,round(255*ease((seat-.07)/.57)))
        for k in ('far','near'):
            hip,knee=b[k+'Thigh']
            front=dict(b)
            front[k+'Thigh']=[(mix(hip[0],knee[0],.58),knee[1]+2.25),knee]
            p.leg(front,s,k)
        p.ctx.restore()
    p.arm(b,dict(s,sway=s['nearWrist']/5),'near')
    p.face(b['head'][0],s)
    if 'watch' in s:
        _raised_hand(s,b)
    elif s['showCup']>0:
        # Fingers must remain visibly hooked over the cup handle even when the
        # far hand crosses the outline of the cheek to bring the tea up.
        x,y=b['farHand'][0]
        p.move(x,y,s['twist'],s['showCup'],s['showCup'])
        p.oval('df854b',.19,0,6.9,6.68,1.48)
        p.oval('ffb46e',.76,0,5.81,5.41)
        for j in [1,0,-1]:
            p.move(-2.6,j*3.32,-j*8)
            p.box('e67a3e',-3.91,-2.04,8.1,4.62,2.13,1.24)
            p.box('ffb46e',-3.46,-1.63,7.26,3.27,1.96)
            p.line('ffdb9c',1.02,-2.84,-.26,(-.5,-1))
            p.end()
        p.end()


def _shadow(s,b):
    h=b['spine'][0][1]
    f=ease((73.91-h)/34)
    p.oval('%02x201831'%round(54-31*f),b['spine'][0][0]+1,97,30-11*f,3.6-1.1*f)
    for k in ('far','near'):
        a=88*(1-ease(s[k+'Lift']/4))
        if a>0:
            p.oval('%02x201831'%round(a),b[k+'Boot'][0][0]+1,98-(k=='far'),13,1.57)


def _on_lid(s,b):
    x,y=b['spine'][0]
    weight=s['weight']
    p.oval('%02x241833'%round(108*weight),x+2,y+5.38,27.2,2.95)
    p.oval('%02x3c1e2b'%round(79*weight),x+2,y+6.41,32,2.55)


def _brace(who,i):
    # Lao Jiao spots the passenger first. Dali tries to keep his eyes on
    # the bar until the passenger actually takes off. Anticipation and breath
    # can affect the rib cage, but never the bar, palms or either planted boot.
    assert who in ('dali','laojiao') and 0<=i<169
    right=who=='laojiao'
    def c(*keys):
        return curve(i,*keys)
    preload=c(0,0, 8,.45, 17,-.28, 29,-.39, 38,.13, 44,.88, 50,-.32, 57,.26, 61,0,
              111,0, 116,.51, 122,-.48, 130,.06, 149,-.16, 153,.24, 168,0)
    effort=c(0,0, 12,.38, 22,.52, 32,.74, 42,1, 57,.89, 74,.58, 98,.84,
             111,.94, 120,.43, 135,.13, 149,.55, 168,0)
    if right:
        breath=c(0,0, 10,1, 20,-.86, 34,.35, 51,.64, 62,-1.27, 79,1.48, 93,-1.31,
                 107,.96, 122,-1.21, 141,.83, 155,-.61, 168,0)
        glance=c(0,0, 7,.73, 13,.54, 18,1, 33,1, 43,.4, 56,.89, 68,.7,
                 77,.14, 86,.83, 105,.95, 112,.43, 122,1, 137,.86, 151,-.09, 168,0)
        tilt=c(0,0, 13,-3.8, 24,-9.35, 34,-7.82, 45,6.23, 55,-5.19, 70,-3.2,
               79,1.2, 88,-4.88, 102,-4.1, 117,1, 127,-8, 140,-4.92, 152,3.17, 168,0)
        blink=c(35,0, 40,1, 45,1, 52,0, 89,0, 93,1, 95,1, 100,0, 148,0, 151,1, 157,0)
        brow=c(0,0, 9,1.45, 28,1.74, 41,-.59, 49,-.34, 64,1.11, 79,-.41, 87,-.34,
               100,.39, 112,-.6, 126,1.47, 138,.89, 150,-.44, 168,0)
        jaw=c(0,1, 15,.79, 27,.54, 44,1, 60,.76, 77,.5, 84,.99, 101,.63, 115,1,
              126,.42, 144,.7, 154,.94, 168,1)
    else:
        breath=c(0,0, 10,-.47, 22,.93, 33,-.76, 54,-.55, 71,1.37, 87,-1.11, 101,.93,
                 117,1.24, 126,-.27, 137,.53, 149,-.59, 158,.72, 168,0)
        glance=c(0,0, 9,-.18, 19,.86, 27,1, 38,.84, 48,-.12, 61,.61, 83,.81, 94,.39,
                 109,.78, 115,.59, 127,1, 137,.8, 144,.23, 152,-.22, 168,0)
        tilt=c(0,0, 11,1.4, 23,-6.97, 34,-8.41, 46,5.47, 54,-1.23, 72,-4.37,
               85,-2.71, 98,-1.44, 110,-5.22, 117,-1, 130,-7.61, 140,-5, 155,2.29, 168,0)
        blink=c(12,0, 15,.81, 19,0, 40,0, 44,1, 49,.96, 56,0, 107,0, 111,1, 116,1, 122,0)
        brow=c(0,0, 15,.57, 28,1.51, 34,1.37, 44,-.64, 52,-.47, 70,.76, 83,.26,
               99,-.21, 119,.01, 130,1.22, 144,.67, 154,-.21, 168,0)
        jaw=c(0,1, 12,.91, 23,.36, 33,.46, 41,1, 68,.95, 86,.61, 101,.84, 113,1,
              131,.42, 143,.61, 155,.82, 168,1)
    s,b=actions.supported(BRACED,px=rise(i),breath=breath+preload)
    delay=0 if right else 1
    helmet=curve(i-delay,0,0, 14,.24, 25,-.32, 37,-.13, 41,-.77, 47,1.61,
                 53,-.47, 60,.28, 71,0, 84,.16, 96,-.11, 115,.47, 120,1.07,
                 126,-.55, 135,.21, 144,0, 155,.41, 162,-.13, 167,0)
    s.update(blink=blink,brow=s['brow']+brow,pitch=s['pitch']+tilt,helmet=helmet,
             alert=min(0,-1.31*glance),look=max(-.31,s['look']-1.07*glance),mouth=jaw,
             lean=s['lean']+1.57*preload-.82*breath-.79*effort)
    # The shoulders fold under weight, with a half-beat of follow-through
    # in the jaw. The original 2x lift sockets are never re-solved.
    recoil=curve(i-delay,0,0, 14,.11, 24,-.44, 36,-.21, 41,-.6, 46,1.52,
                 54,-.39, 64,.12, 81,-.22, 94,.14, 113,.46, 118,.9, 127,-.42, 138,.13, 167,0)
    for j in (0,1):
        actions.joint(b,'head',j,-2.83*effort-.74*glance,1.11*preload+recoil)
    for k in ('near','far'):
        actions.joint(b,k+'Sleeve',0,-.93*effort,.39*breath)
        for name,j in [('Sleeve',1),('Arm',0)]:
            actions.joint(b,k+name,j,-.64*effort,.39*preload+.26*breath)
    return s,b


def _brace_layers(who,i):
    pose=_brace(who,i)
    img,x=p.frame(0,[pose])
    def shadow():
        bones=pose[1]
        p.oval('36201831',bones['spine'][0][0]+1,97,30,3.6)
        for k in ('far','near'):
            p.oval('58201831',bones[k+'Boot'][0][0]+1,98-(k=='far'),13,1.57)
    # Split shadow-only pixels from the actual R3 raster so that subpixel
    # coverage along the boot is preserved at both cuts into the solo atlas.
    floor=p.render(128,x/2,shadow)
    ink=ImageChops.difference(img.getchannel('A'),floor.getchannel('A')).point(lambda a:255 if a else 0)
    blank=Image.new('RGBA',img.size)
    person=Image.composite(img,blank,ink)
    shade=Image.composite(blank,img,ink)
    left=(x-189)/2
    right=who=='laojiao'
    if right:
        person=person.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        shade=shade.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        left=306-left-person.width/2
    if 'trio_picture' in img.info:
        s,b=pose
        bones={k:(tuple(u[:2]),tuple(v[:2])) for k,(u,v) in b.items()}
        body=p.render(128,x/2,lambda:p.draw_worker(bones,s,shadow=False))
        p.compose_picture(person,[(body,(0,0),right)],clear=True)
        p.compose_picture(shade,[(floor,(0,0),right)],clear=True)
    return {who:(person,left,0,12 if right else 11),'prop_'+who+'Shadow':(shade,left,0,2)}


def layers(who,clip,i):
    if clip=='brace':
        return _brace_layers(who,i)
    assert 0<=i<LENGTH[clip] and who==('laojiao' if clip=='watch' else 'aliu')
    watch=clip=='watch'
    seated=clip=='ride' and 28<=i<128
    z=14 if seated else 5
    if clip in ('yawn','watch'):
        s,b=_gesture(i,watch)
    else:
        s,b=_passenger(clip,i)
    layers={}
    def put(name,fn,depth,top):
        def render():
            p.move(80 if watch else 0,-top,0,-1 if watch else 1,1)
            fn(s,b)
            p.end()
        img=p.render(128,-22,render,max_height=256)
        if (box:=img.getbbox()) and box[3]==img.height:
            # The fully stretched toe-off pose is taller than an R3 cell.
            # Render its lower margin on the identical integer pixel grid.
            top+=85
            bottom=p.render(128,-22,render)
            top-=85
            extended=Image.new('RGBA',(img.width,img.height+52))
            extended.paste(img)
            extended.paste(bottom.crop((0,24,img.width,86)),(0,194))
            p.extend_picture(img,extended)
            img=extended
        r=img.getbbox()
        if not r:
            return
        x0,y0,x1,y1=r
        assert x0>0 and x1<img.width
        assert 0<y0 and y1<img.height,(name,clip,i,top,r)
        left=(245 if watch else 153)-62
        layers[name]=(img,left,top,depth)
    put('prop_'+who+'Shadow',_shadow,2,0)
    # Keep the same pixel grid on the way up and down.
    top=min(0,math.floor(b['head'][0][1]-34))
    if clip=='ride' and 37<=i<=118:
        s['weight']=curve(i,36,0, 40,.72, 45,1, 52,.89, 60,.94, 111,.94, 115,1, 119,0)
        put('prop_aliuSeat',_on_lid,13,0)
    put(who,_body,z,top)
    if s.get('showCup',0)>0:
        put('prop_tea',_tea,z+1,math.floor(b['farHand'][0][1])-40)
    return layers
