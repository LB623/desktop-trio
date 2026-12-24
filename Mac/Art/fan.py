"""The desk fan. At 60 Hz the two plugs close at 39, separate at 155.
The blueprint leaves the fingers on 114 and reaches the face on 123.
All coordinates are in desktop points, Y down. Positive X faces stage right.
"""
from math import sin, cos, pi, radians
import cards
import ink as p
from performance import curve, ease, mix

LENGTH=288


def _fan(i):
    # The base slides first. A loose swivel lets the guard lag behind, then
    # settle. The blade accumulates angle from an integrated speed envelope.
    x=curve(i, 66,112, 71,110.6, 81,128, 94,171.5, 99,176, 105,175,
            198,175, 208,171, 223,126, 236,112)
    turn=curve(i, 68,0, 74,-.12, 83,.22, 99,1.08, 106,.94, 113,1, 206,1, 234,0)
    start=max(0,min(1,(i-39)/28))
    coast=max(0,min(1,(i-155)/57))
    def integral(v): return (1-.5*v)*v**3
    cycles=28*integral(start)+max(0,min(i-67,88))+57*(coast-integral(coast))
    speed=ease(start)-ease(coast)
    return x,turn,15.4*cycles,speed


def _plugs(i):
    x=61+curve(i, 0,0, 24,1, 40,2.36, 51,.87, 81,1.68, 120,.45, 129,-.58,
              145,-2.19, 159,.48, 181,1.27, 214,.48, 250,-1.6, 287,0)
    gap=curve(i, 0,9, 19,10, 26,11.3, 36,2.1, 39,0, 154,0,
              164,12.8, 171,10.24, 183,11, 215,9.84, 251,11, 287,9)
    y=curve(i, 0,76, 14,68, 27,64.1, 39,66, 44,66.8, 53,65, 77,66.1, 106,67.55,
            120,66.3, 129,61.74, 137,64.29, 148,68.4, 156,66, 166,63.2, 183,67.84,
            207,68.47, 235,66.48, 253,71.7, 275,76)
    tilt=curve(i, 0,0, 16,.7, 27,-.81, 36,0, 155,0, 166,2.17, 176,-.87,
               198,-.39, 239,1.84, 271,0)
    return (x-gap-15,y+tilt),(x+gap+15,y-tilt)


def _captain(i):
    # The print hits fabric, not a fixed stage mark. The skull recoils before
    # the loose hardhat, with two little shakes to dislodge the sheet.
    c=lambda *k:curve(i,*k)
    lean=c(0,0, 14,8.71, 25,6.73, 40,-1.12, 58,2.46, 80,.43, 99,4.3,
           110,6.11, 119,2.95, 127,-12.16, 136,-6.68, 147,-9.41, 156,-5.15,
           164,-10.82, 174,-4.78, 184,-8.12, 197,-5.71, 211,4.22, 223,9.93,
           238,4.48, 254,1.24, 270,-2.46, 287,0)
    dip=c(0,0, 15,3.8, 32,.34, 43,-.3, 66,1.2, 88,.37, 113,2.59,
          124,.47, 130,2.62, 140,.37, 149,1.82, 164,.37, 180,1.44, 194,.66,
          204,2.77, 218,3.51, 238,.11, 252,.87, 269,.24, 287,0)
    pitch=c(0,-3, 14,9.41, 28,5, 47,3.1, 73,.44, 94,6.11, 110,7.64, 121,-1.24,
            127,-13.13, 136,-5.36, 146,-12.51, 153,-3.32, 160,-11.62, 168,-4.19,
            179,-12.61, 193,-5.53, 203,6.74, 222,11.2, 234,4.7, 250,-2.67, 264,2.5, 287,-3)
    return lean,dip,pitch


def _paper(i):
    # Basis of a flexible sheet, local coordinates -1..1 across and down.
    # The left thumb catches the high edge, the second catches up on the lift.
    c=lambda *k:curve(i,*k)
    x=c(0,177, 13,177, 25,220, 38,243.57, 52,243, 74,241.63, 96,242.44,
        111,239.8, 117,236.73, 123,239, 196,245, 209,228, 219,214, 232,198, 247,178, 287,178)
    y=c(0,65, 14,64, 24,57, 39,60.58, 65,61.21, 86,60.38, 104,56.18,
        113,50.13, 120,34.11, 123,28, 195,28, 209,42.7, 222,55.41, 243,64.41, 248,65)
    angle=c(0,0, 11,0, 21,6.48, 29,-2.8, 49,1.06, 65,-.43, 98,2.13, 109,5.61,
            116,13.86, 122,4, 196,4, 210,-12.36, 221,-4.72, 236,2.12, 247,0)
    width=c(0,23.46, 13,23.46, 37,30.33, 108,30.33, 117,27, 123,25.6,
            181,25.6, 199,26.96, 221,24.6, 246,23.46)
    depth=c(0,6, 13,6, 26,13.51, 38,13.44, 104,14.51, 113,16.82, 122,12.93, 128,11.23,
            171,11.23, 201,12.73, 221,14.44, 247,6)
    pinned=c(115,0, 123,1, 196,1, 209,0)
    if pinned:
        lean,dip,pitch=_captain(i)
        # Head anchor from cards._joint + mirrored local nose socket.
        a=radians(-pitch)
        x=mix(x,245-3.1-.69*lean-8.15*cos(a)+2.36*sin(a),pinned)
        y=mix(y,30.17+1.38*dip+.03*lean-8.15*sin(a)-2.36*cos(a),pinned)
        angle=mix(angle,-pitch-1.24,pinned)
    wind=c(90,0, 99,.27, 105,.56, 113,1, 119,.78, 124,.49, 146,.71, 164,.53, 190,.23, 204,0)
    bend=c(0,0, 14,0, 30,.41, 44,.27, 94,.42, 111,.6, 121,.78, 127,1.17,
           137,.87, 182,.93, 191,.81, 204,.51, 221,.24, 247,0)
    a=radians(angle)
    def xy(u,v):
        curl=wind*(2.3*sin(i*.41+u*2.51+v)+1.67*sin(i*.31-u*.2+v*2.34))
        edge=abs(u)**3
        px=u*(width-2.86*bend*(1-v*v)+curl*.49)
        py=v*depth-bend*(2.9+1.21*v)*(edge-.22)
        py+=edge*curl-3.62*wind*max(0,-u)**2*max(0,-v)**2
        return x+px*cos(a)-py*sin(a),y+px*sin(a)+py*cos(a)
    return xy


def _step(i):
    # The near boot crosses behind the table, then the far heel gathers.
    # On the return the order is reversed. During stance, translating the
    # ankle back by the pelvis travel keeps both planted shoes fixed.
    return curve(i, 79,0, 84,1.11, 93,-7.3, 103,-18.75, 111,-20,
                 198,-20, 208,-19, 220,-8.5, 232,.62, 239,0)


def _stride(i,s,b):
    for k,a,m in [('near',78,219),('far',94,203)]:
        travel=-20*(ease((i-a)/18)-ease((i-m)/18))-_step(i)
        in_air=sin(pi*max(0,min(1,(i-a)/18)))+sin(pi*max(0,min(1,(i-m)/18)))
        up=5.36*in_air
        for joint,idx in [('Boot',0),('Boot',1),('Calf',1)]:
            x,y=b[k+joint][idx]
            b[k+joint][idx]=(x+travel,y-up)
        x,y=b[k+'Thigh'][1]
        b[k+'Thigh'][1]=b[k+'Calf'][0]=(x+travel*.48+2.76*in_air,y-up*.63)
        s[k+'Lift']=up


def _pose(who,i):
    pose=cards._pose(who,'open',0)
    if i in (0,LENGTH-1): return pose
    c=lambda *k:curve(i,*k)
    blink=lambda *f:max(cards._arc(i,k) for k in f)
    pose['active']=ease(i/16)*(1-ease((i-256)/23))
    if who=='dali':
        (x,y),(u,v)=_plugs(i)
        pose.update(nx=x-61,ny=y,fx=u-61,fy=v,
            lean=c(0,0, 15,4.38, 33,1.42, 40,3.22, 51,-1.4, 69,.82, 99,1.2, 118,3.57,
                   128,-6.72, 138,-2.43, 151,1.21, 165,-5.12, 176,.87, 193,-1.27,
                   219,2.1, 243,-1, 258,3.08, 274,-.8, 287,0),
            dip=c(0,0, 12,2.06, 30,.38, 40,1.92, 48,-.21, 68,1.26, 94,.32, 113,1.32,
                  121,1.76, 129,-.26, 139,.52, 153,2.27, 164,-.1, 173,1.41, 195,.36,
                  218,1.34, 240,.48, 260,2.09, 277,.27, 287,0),
            pitch=c(0,-3, 14,7.3, 24,3.27, 39,8.87, 53,-2.74, 77,.96, 97,-2.4, 119,.95,
                    127,-9.24, 137,-2.57, 149,6.57, 157,5.43, 167,-6.52, 179,-1.36, 207,-3.41,
                    227,2.2, 241,-1.88, 258,6.44, 272,1.06, 287,-3),
            gaze=c(0,0, 8,-6.1, 35,-5.74, 44,-1.21, 56,0, 102,-.4, 110,0, 137,0,
                   143,-5.8, 157,-6.3, 166,0, 215,0, 228,-.9, 240,-.1, 252,-5.84, 266,0),
            look=c(0,0, 12,.88, 42,1, 49,.39, 66,.21, 104,.24, 123,-.31, 135,-.33,
                   142,.82, 154,.97, 167,-.32, 201,.29, 224,.35, 235,.07, 258,.97, 275,0),
            brow=c(0,0, 17,-.43, 40,-.76, 49,.61, 107,.17, 125,1.16, 143,.44, 158,-.43, 174,.51, 235,-.19, 280,0),
            blink=blink(17,40,91,139,160,210,265),
            mouth=c(29,0, 39,.92, 48,0, 119,0, 128,1, 137,.61, 146,.42, 159,1, 174,0),
            rim=c(1,0, 13,.73, 24,0, 41,.83, 46,-.44, 57,0, 124,0, 130,-.81, 137,.88, 149,0,
                  159,.71, 166,-.6, 179,0, 261,.67, 272,0))
    elif who=='aliu':
        base,turn,_,speed=_fan(i)
        step=_step(i)
        # A-Liu gets one breath of air before he oversteers. His wrist is
        # fixed to the base both on the outward shove and on the return.
        contact=c(49,0, 65,1, 99,1, 111,0, 185,0, 198,1, 236,1, 248,0)
        wobble=sin(i*.24)*.59+sin(i*.53)*.36
        laugh=c(121,0, 138,1, 167,.87, 187,0)
        grin=sin(i*.38)*laugh
        pose.update(nx=mix(c(0,-25.4, 16,-17, 39,-17.8, 56,-21.7, 111,-15, 150,-8, 176,-15,
                         195,-3, 235,-26, 258,-18, 276,-24, 287,-25.4),base+c(74,8.92, 86,-5.60, 95,-17.13, 207,-17.13, 218,-5.60, 231,8.92)-153-step,contact),
            ny=mix(c(0,75.66, 24,55.89, 42,56.66, 58,52.8, 112,59.8, 133,59, 168,58, 185,60,
                     240,58, 258,61, 287,75.66),61.3,contact),
            fx=c(0,27.4, 18,21, 41,22, 73,22, 88,26, 98,31, 114,26, 125,18,
                 136,14, 146,17, 155,12, 166,15, 185,19, 200,31, 216,27,
                 230,27, 248,26.4, 265,23, 287,27.4),
            fy=c(0,76.16, 16,58.2, 43,55.4, 79,52, 101,44.12, 117,52,
                 129,54, 140,51, 149,54, 164,52, 185,51, 196,48, 210,53, 229,57, 251,62, 266,63, 287,76.16),
            lean=c(0,0, 20,2, 42,-3, 59,-6.27, 72,-9.3, 89,2.68, 99,3.73, 114,-5.68,
                   128,-10.1, 155,-8.57, 169,-9.61, 189,-1.24, 204,2.71, 228,-1.36,
                   246,4.73, 264,.88, 287,0),
            dip=c(0,0, 24,.91, 43,1.17, 56,2.94, 71,2.01, 83,.09, 101,2.14, 122,-.21,
                  152,1.11, 170,.89, 194,1.27, 218,.13, 231,2.31, 247,1.55, 263,.39, 287,0)+grin*.66+c(75,0,81,.62,89,-.45,99,.7,105,-.41,111,0,203,0,215,-.38,220,.47,231,-.41,239,0),
            pitch=c(0,-3, 15,2.44, 39,-2.35, 54,-8.21, 72,-6.9, 85,3.77, 99,7.3, 112,-1.44,
                    128,-8.37, 145,-4, 168,-3.36, 190,3, 207,6.3, 226,2.85, 243,8.47, 268,-1.53, 287,-3)
                    +wobble*speed+grin*3,
            gaze=c(0,0, 9,-8.2, 33,-8.6, 49,-9, 68,-9.3, 79,-5.9, 91,0, 121,-.32,
                   127,-.3, 183,-.3, 198,-6.52, 211,-1.67, 230,-.4, 246,-2.3, 269,0),
            look=c(0,0, 14,.78, 45,.34, 68,.64, 91,.81, 109,.48, 117,.07,
                   145,-.3, 182,.19, 199,.79, 212,.41, 244,.87, 264,.24, 287,0),
            smile=c(0,0, 48,.4, 62,.72, 74,.44, 110,.57, 129,1, 171,.95, 182,.58, 224,.13, 275,0),
            blink=max(blink(21,85,112,188,221,253),c(44,0, 55,1, 66,.96, 73,0, 126,0, 134,.99, 154,1, 161,0)),
            brow=c(0,0, 39,.66, 72,.19, 103,-.67, 119,1.06, 157,-.67, 179,.47, 258,0),
            rim=wobble*speed*.84,point=c(123,0, 138,1, 170,.98, 186,0))
        if i>=212:
            x,y=_paper(i)(-.92,.53)
            hand=c(212,0, 220,1, 250,1, 266,0)
            pose['fx']=mix(pose['fx'],x-153-step,hand)
            pose['fy']=mix(pose['fy'],y,hand)
    else:
        lean,dip,pitch=_captain(i)
        paper=_paper(i)
        x,y=paper(-.89,.49)
        u,v=paper(.89,.49)
        far=c(17,0, 36,1, 113,1, 121,0, 182,0, 197,1, 218,1, 231,0)
        near=c(24,0, 36,1, 113,1, 123,0, 183,0, 196,1, 220,1, 235,0)
        catching=c(0,0, 13,1, 25,1, 34,0)
        x2,y2=paper(.89,.47)
        wind=c(119,0, 128,1, 159,.97, 185,0)
        pose.update(fx=mix(mix(c(0,27.4, 36,30, 120,32, 128,39, 145,29, 162,37, 182,28,
                                  226,37, 243,34, 264,24, 287,27.4)+wind*4*sin(i*.26),245-x2,catching),245-x,far),
            fy=mix(mix(c(0,76.16, 33,62, 120,41, 128,35, 143,40, 158,27, 172,49,
                         186,39, 228,58, 257,66, 287,76.16)+wind*4*sin(i*.39),y2,catching),y,far),
            nx=mix(c(0,-25.4, 32,-19, 117,-30, 135,-40, 149,-31, 163,-42, 184,-28, 207,-19,
                     225,3, 247,-12, 266,-23, 287,-25.4)+wind*3*cos(i*.33),245-u,near),
            ny=mix(c(0,75.66, 38,62, 116,49, 131,31, 147,47, 161,31, 176,46, 185,34,
                     225,58, 240,64, 269,68, 287,75.66)+wind*5*cos(i*.32),v,near),
            lean=lean,dip=dip,pitch=pitch,
            blink=blink(12,54,87,120,136,152,196,214,239,269),
            brow=c(0,0, 27,.4, 85,.11, 105,-.5, 114,1.33, 124,.67, 197,-.33, 225,.38, 265,-.45, 287,0),
            mouth=c(90,0, 113,.88, 124,1, 175,.89, 194,1, 211,.24, 229,0),
            rim=c(0,0, 14,.71, 26,-.35, 44,0, 112,.2, 122,-.91, 128,1.43, 135,-.6, 164,.33, 182,-.4, 198,.27, 208,.68, 219,-.18, 239,.31, 267,0)+wind*.53*sin(i*.41),
            look=c(0,0, 11,.91, 38,.83, 72,.46, 105,.83, 119,-.16, 187,-.19, 199,.39, 220,.76, 234,.62, 241,.02, 265,-.21, 281,0),
            gaze=c(0,0, 17,-1.11, 38,-6.34, 56,-6.81, 67,-1.7, 83,-6.2, 112,-3, 123,0, 212,-1, 231,-.93, 244,0, 268,-1, 287,0))
    handoff=ease(i/12)*(1-ease((i-263)/24))
    return cards._mix(cards._pose(who,'open',0),pose,handoff)


def _board():
    p.move(153,0)
    p.box('7e3d2b',-56,64,112,11,1.62,1.94)
    p.box('cf7034',-54.79,65,109.58,8,1.19)
    p.poly('ffc768',-56,65,(-49,58),(49,58),(56,65),sw=1.64)
    p.line('ffebae',1.04,-51,63,(51,63))
    p.line('ee9d48',2.61,-51,67,(50,67))
    for x in (-34,-14,22,39):
        p.line('a9562e',1.2,x,71,(x+5,71),(x+7,70))
    for x in (-48,48):
        p.oval('563747',x,70,2.2)
        p.box('ccbc95',x-1,68.9,2,1)
    p.end()


def _plug(x,y,male):
    p.move(x,y,0,1 if male else -1,1)
    if male:
        for j in (-3,3):
            p.box('b7a9a9',12.6,j-1.57,9.5,3.14,.79,1.36)
            p.box('fff4db',13.41,j-1,7.62,.86)
    p.box('454361',-10,-4.23,18,8.46,2.26,1.76)
    p.box('302a49',1,-6.8,13.83,13.6,2.24,1.6)
    p.box('585475',3,-5.63,10.5,9.91,1.76)
    p.box('90899f',4,-4.82,8.51,2.6,1.4)
    p.box('f2dfbd',5,-4.17,3.06,1.17,.34)
    p.box('28213a',11.5,-6.87,3.42,13.74,.48,1.04)
    p.box('887e9c',12.41,-5.28,1.42,7.13,.4)
    p.end()


def _cables(i):
    (a,b),(x,y)=_plugs(i)
    base=_fan(i)[0]
    slack=curve(i,0,0, 31,-2, 53,3, 72,1, 106,-3, 154,-4, 167,2,
                181,-1, 195,3, 222,-2, 248,1, 287,0)
    for color,width in ((p.INK,5.26),('524562',2.55)):
        p.line(color,width,a-5,b,(a-18,b-1,18,95+slack,3,92))
        r=base-9
        p.line(color,width,x+6,y,(x+17,y+6,x+11,86+slack,x+21,85+slack),
               (mix(x+21,r,.51),86+slack,r-11,67,r,64))


def _motor(x,turn,angle,speed):
    p.oval('692d1727',x+1,64,17,2.94)
    p.box('397483',x-4.91,43,8.6,20,1.73,1.82)
    p.box('69c7b4',x-2.84,47,3.45,13,1)
    p.path('296073',[x-14,65,(x-14,58,x-9,57,x-4,57),(x+7,57),(x+14,58,x+14,65)],1.8)
    p.path('7ddac3',[x-12.3,63.4,(x-12.3,59.5,x-8,58.42,x-4,58.38),(x+7,58.37),(x+12,60,x+12.4,63.4)])
    p.line('d6fcd8',1.39,x-10,61.84,(x-8,59.41,x+1,59.86))
    p.box('fd4440',x+6,57.32,4.24,3.38,.71,1.2)
    p.box('fffcd4' if speed>.03 else 'af3a3a',x+7,57.71,2.62,1.26,.48)
    p.move(x,39.5)
    w=.76-.22*turn
    p.oval('295975',-8.7-3*turn,0,7.2,9.1,1.7)
    p.oval('53b8a9',-9.4-2*turn,0,6.8,7.55)
    p.oval('d6ffcd',-11.67-2*turn,-2,1.69,3.44)
    p.oval('346479',-.27,0,17.91*w+1.6,18.65,1.88)
    p.oval('67cebb',.25,0,17.91*w+.9,17.96)
    p.oval('27556b',3.1,0,17.63*w,17.63,1.51)
    p.oval('16405a',3.1,0,15.7*w,15.7)
    p.end()


def _blades(x,turn,angle,speed):
    p.move(x+3.1,39.5,0,.76-.22*turn,1)
    for j in range(3):
        p.move(0,0,angle+120*j)
        p.path('e3b474',[-1,-2,(-6.12,-6.37,-10,-12,-3.74,-14.43),
                          (1.73,-16.77,7.73,-13.62,6.2,-8.77),
                          (5.72,-6,2.6,-4.73,1.87,-2)],1.02,'223953')
        p.poly('fff8c7',-.48,-3.73,(-7,-11,-6.82,-12.43,-2.78,-13.64),
               (1.46,-15.21,6.6,-12.15,4.78,-9.13),(3.67,-6.65,1.47,-6.96,-.48,-3.73))
        p.line('fffff2',1.36,-2.86,-12.04,(-1.62,-13.51,2.4,-12.21))
        p.end()
    p.end()


def _guard(x,turn,angle,speed):
    p.move(x+3.1,39.5,0,.76-.22*turn,1)
    p.oval(None,0,0,17.41,17.41,1.64,'b7f6de')
    p.oval(None,0,0,12.75,12.75,.82,'9168baca')
    for j in range(4):
        p.move(0,0,20+45*j)
        p.line('d590e6d0',1.06,-17.39,0,(17.39,0))
        p.end()
    p.end()
    p.oval('51b7ac',x+4.29,39.5,4.75-1.35*turn,5.07,1.36)
    p.oval('b4f5da',x+4.63,38.4,2.74-.92*turn,2.92)
    p.box('fffbe2',x+4.1,36.9,1.68,1.74,.63)


def _wind(x,turn,angle,speed,i):
    # Deliberately short gusts. Once the stream is aimed at the paper each
    # ribbon has its own phase and never crosses the helmet or the eyes.
    if speed<.036: return
    edge=x+16.5-3.31*turn
    end=x+29.1+turn*18.46
    for j in [-1,0,1]:
        q=(angle/335+.3*j)%1
        blend=max(0,sin(pi*q))**.58*speed
        if blend<.05: continue
        a=edge+q*4.14
        b=mix(edge,end,.48+.55*q)
        y=40+6.88*j+1.3*sin(.16*i+j)
        c=y-1.47-1.26*cos(.31*i+j)+turn*j*1.51
        p.ctx.saveLayerAlpha(None,round(237*blend))
        for col,t in (('306b9d',3.11),('88ebfd',1.93),('e8ffef',.87)):
            p.line(col,t,a,y,(mix(a,b,.29),y-5.69,mix(a,b,.61),c+4.75,b,c))
        p.ctx.restore()


def _print(i):
    uv=_paper(i)
    def stroke(color,w,*pts):
        xy=[uv(*q) for q in pts]
        p.line(color,w,*xy[0],*xy[1:])
    def rect(color,h,sw=0):
        points=[]
        for j in range(8): points.append(uv(h*(j*.25-1),-h))
        for j in range(6): points.append(uv(h,h*(j/3-1)))
        for j in range(8): points.append(uv(h*(1-j*.25),h))
        for j in range(6): points.append(uv(-h,h*(1-j/3)))
        p.poly(color,*points[0],*points[1:],sw=sw)
    rect('f7efd2',1,1.68)
    rect('1e76ae',.906)
    rect('40ade0',.848)
    for j in range(-4,5):
        stroke('8ddaf1',.62,(j*.16,-.83),(j*.16,.83))
    for j in range(-2,3):
        stroke('8ddaf1',.61,(-.84,j*.29),(0,j*.29),(.83,j*.29))
    white='fffbdf'
    stroke(white,1.42,(-.75,.54),(-.75,-.21),(-.5,-.21),(-.5,-.52),(-.18,-.52),(-.18,-.16),(-.06,-.16),(-.06,.54),(-.75,.54))
    for j in range(3):
        u=-.59+j*.18
        stroke(white,1.1,(u,.48),(u,-.08))
    stroke(white,1.55,(.02,-.03),(.39,-.6),(.77,-.03),(.02,-.03))
    stroke(white,1.4,(.12,-.04),(.12,.56),(.7,.56),(.7,-.04))
    stroke(white,1.19,(.3,.54),(.3,.21),(.47,.21),(.47,.54))
    a,b,c=uv(-.73,-.91),uv(-.97,-.64),uv(-.91,-.94)
    p.poly('fffef2',*a,b,c,sw=.7,edge='356689')


def _alarm():
    for x,y,r in ((-31,11,-24),(-40,15,-53)):
        p.move(x,y,r)
        p.path('269fea',[-1.32,2,(-6.75,-7,-3.11,-10,.68,-8.67),
                       (3.71,-7.93,3.21,-2.17,-1.32,2)],1.55)
        p.line('b9ecfe',1.42,-2,-6,(-1,-7.2))
        p.end()


def _hands(who,pose,b,i,hands):
    if who=='dali':
        cards._hands(who,pose,b)
        return
    if pose['active']<.01: return
    p.ctx.saveLayerAlpha(None,round(255*ease(pose['active']*2)))
    for k in hands:
        x,y=b[k+'Hand'][0]
        x-=40
        ex,ey=b[k+'Arm'][0]
        ex-=40
        protect=ease((62-y)/6) if who=='laojiao' else 1
        if protect>0:
            # The hands cross the table lip and the paper passes behind them.
            # Bring forward the forearms, never the upper arm or the torso.
            p.ctx.saveLayerAlpha(None,round(255*protect))
            p.line(p.INK,14.4,ex,ey,(x,y))
            p.line('d27648',11.16,ex,ey,(x,y))
            p.line('ffb16e',8.61,ex+.12,ey-1,(x,y))
            if who=='aliu':
                p.move(ex,ey,p.link((ex,ey),(x,y)))
                p.box('3f517f',-7.58,-3.71,15.16,7.62,2.04,1.55)
                p.box('7294b9',-6.65,-2.76,13.3,4.7,1.12)
                p.box('adc5dc',-4.74,-1.63,6.2,1.83,.76)
                p.end()
            p.ctx.restore()
        spread=curve(i,118,0, 125,1, 179,1, 192,0) if who=='laojiao' else 0
        if spread>0:
            p.move(x,y,(-1 if k=='near' else 1)*(21+8*sin(i*.31)),spread,spread)
            for d in (-1.5,-.5,.5,1.5):
                p.move(2.99*d,-2.88,d*25)
                p.box('ffd793',-2.57,-10.5+abs(d),5.14,13.5,2.57,1.44)
                p.box('fff3d3',-2.02,-9.8+abs(d),3.91,8.8,1.91)
                p.end()
            p.end()
        cards._hand(who,k,x,y,pose['point'] if k=='far' else 0)
    p.ctx.restore()


def _props(add,i,alpha):
    x,turn,angle,speed=_fan(i)
    fan=(x,turn,angle,speed)
    a,b=_plugs(i)
    def legs():
        p.move(153,0)
        cards._table_legs()
        p.end()
    add('prop_legs',5,legs,153,alpha)
    add('prop_board',6,_board,153,alpha)
    add('prop_cables',7,lambda:_cables(i),89,alpha,190)
    add('prop_plug',8,lambda:_plug(*a,True),a[0],alpha,50)
    add('prop_socket',9,lambda:_plug(*b,False),b[0],alpha,50)
    add('prop_fanBase',8,lambda:_motor(*fan),x,alpha,52)
    add('prop_blades',9,lambda:_blades(*fan),x,alpha,52)
    add('prop_guard',10,lambda:_guard(*fan),x,alpha,52)
    add('prop_fx_wind',11,lambda:_wind(*fan,i),x+34,alpha,70)
    for tick in (39,155):
        if tick-4<i<tick+12:
            def spark():
                middle=(a[0]+b[0])/2
                p.move(middle,(a[1]+b[1])/2)
                f=curve(i,tick-4,0,tick,1.1,tick+4,.87,tick+12,0)
                for d in (-1,1):
                    p.move(0,8.64*d,0,f,-d*f)
                    p.poly('ffbc1a',-2,.9,(-6,-4),(-2,-2),(.36,-9),(2,-3),(6,-5),(2,.9),sw=1.44)
                    p.line('fff2ab',1.23,0,-4,(.42,-.18))
                    p.end()
                p.end()
            add('prop_fx_connect',17,spark,61,alpha,60)
    add('prop_blueprint',12,lambda:_print(i),_paper(i)(0,0)[0],alpha,84)


def layers(who,clip,i):
    assert clip=='fan' and 0<=i<LENGTH
    if i in (0,287): return cards.layers(who,'open',0)
    parts={}
    def add(name,z,draw,middle,opacity=1,width=132):
        if opacity<.002: return
        def paint():
            if opacity<1:p.ctx.saveLayerAlpha(None,round(opacity*255))
            draw()
            if opacity<1:p.ctx.restore()
        left=round(middle-width/2)
        img=p.render(width,left,paint)
        r=img.getbbox()
        if r:
            assert r[0]>0 and r[2]<width*2 and r[1]>0 and r[3]<204,(who,name,i,r)
            parts[name]=img.crop(r),left+.5*r[0],.5*r[1],z
    if who=='props':
        _props(add,i,ease(i/14)*(1-ease((i-258)/22)))
        return parts
    pose=_pose(who,i)
    s,b=cards._joint(who,pose)
    mid=cards.centres[who]
    if who=='aliu':
        _stride(i,s,b)
        mid+=_step(i)
    def person(name,z,draw,alpha=1):
        def local():
            p.move(mid,0,0,-1 if who=='laojiao' else 1,1)
            draw()
            p.end()
        add(name,z,local,mid,alpha)
    def shadow():
        if who!='aliu': return cards._shadow()
        p.oval('36201831',1,97,30,3.6)
        for k in ('near','far'):
            foot=b[k+'Boot'][0]
            a=round(88*(1-ease(s[k+'Lift']/3)))
            if a: p.oval('%02x201831'%a,foot[0]-39,98-(k=='far'),13,1.57)
    person('prop_'+who+'Shadow',1,shadow)
    person(who,3 if who=='aliu' else 4,lambda:cards._body(who,s,b))
    if who=='aliu':
        # The outside hand passes *behind* the fan. The pushing hand stays
        # on the button rail, away from the spinning blades.
        person(who+'_far',13 if i<70 or i>217 else 7.5,lambda:_hands(who,pose,b,i,('far',)))
        person(who+'_near',13.5,lambda:_hands(who,pose,b,i,('near',)))
    else:
        person(who+'_hands',14,lambda:_hands(who,pose,b,i,('near','far')))

    if who=='laojiao' and 115<i<196:
        person('prop_fx_sweat',17,_alarm,curve(i,115,0,126,1,144,.72,167,.89,196,0))
    return parts
