"""Independent actor and prop tracks for the reversible card table, at 60 Hz.

All contacts are authored in stage points, +y downward.  Actor sockets are
relative to the pelvis at rest.  The right actor looks inward, so his sockets
are reflected here.  The table is projected once, in stage coordinates.
"""
import json
from math import asin, cos, pi, radians, sin
from pathlib import Path

from PIL import Image

art = Path(__file__).resolve().parent
import identities
import tap
import ink
from performance import curve, ease, mix

home = json.loads((art/'bake.json').read_text())[0]
lengths = dict(open=32, deal=180, caught=156, work=120, peek=44, resume=48, close=32)
centres = dict(dali=61, aliu=153, laojiao=245, props=153)
edge = ink.INK
tau = 2*pi


def _arc(i, at):
    return curve(i, at-4,0, at-.5,1, at+1,1, at+6,0)


def _timing(clip, i):
    # Angular position is shared by the board and its operator's two wrists.
    if clip == 'caught':
        return curve(i, 24,0, 27,-.022, 33,.465, 41,1.023, 44,.992, 47,1)
    if clip == 'resume':
        return curve(i, 1,1, 4,1.018, 11,.576, 18,-.024, 21,.008, 24,0)
    return float(clip in ('work','peek','close'))


def _projection(f):
    side = asin(8/14)-pi*f
    return 14*sin(side), 2.58*cos(side)


def _sockets(clip, i):
    v,h = _projection(_timing(clip,i))
    return 67-h-v,67+h+v


def _table_legs():
    for side in (-1,1):
        ink.oval('46201831',37*side,98.5,11,1.8)
    for side in (-1,1):
        ink.move(31*side,0,0,side,1)
        for start,end in [((9,73),(-7,96)),((-9,73),(7,96))]:
            sx,sy = start
            ex,ey = end
            ink.line(edge,10,sx,sy,end)
            ink.line('894330',6.8,sx,sy,end)
            ink.line('de8133',4.9,sx,sy-1,(ex,ey-1))
            ink.line('ffb545',1.45,sx+.6,sy,(ex+.6,ey-2.2))
            ink.box('513144',ex-4.9,95,9.8,3.4,1.1,1.19)
        ink.oval('b46027',0,85,3.6,3.7,1.25)
        ink.oval('ffd06d',-.5,84.6,1.84)
        ink.box('fff4bc',-1.8,83.3,1.3,1.4)
        ink.end()
    ink.box('8a452e',-45,71,90,6,1.4,1.7)
    ink.box('d98036',-44,72,88,2.5,.47)
    for x in (-36,36):
        ink.box('d99958',x-1.3,73,2,2)


def _blueprint():
    # Perspective is deliberately slight so the white lines read at 1×.
    ink.poly('eee2ba',-54,7,(-47,-7),(47,-7),(54,7),sw=1.4)
    ink.poly('228ac3',-52,5.3,(-46,-6.8),(46,-6.8),(52,5.3))
    ink.poly('4ab9e9',-48,4.2,(-44,-6.4),(33,-6.4),(39,4.2))
    ink.line('95d6ef',.66,-45,4,(-42,-5),(42,-5),(47,4),(-45,4))
    c='fffbe2'
    for x in (-39,-34,-29,-24,-19,-14,-9,-4,1,6,11,16,21,26,31,36,41):
        ink.line('78c9ec',.49,x,3,(.94*x,-5))
    for y in (-2.1,1):
        ink.line('78c9ec',.59,-44,y,(44,y))
    ink.line(c,1.42,-37,2,(-35,-1.4),(-30,-1.4),(-29,-3.9),(-9,-3.9),(-9,-1.4),(-4,-1.4),(-3,2),(-37,2))
    for x in (-31,-26,-20,-14,-9): ink.line(c,.9,x,1.7,(x,-1.6))
    ink.line(c,1.34,4,-1,(17,-4.7),(30,-1),(4,-1))
    ink.line(c,1.41,7,-1,(7,2),(27,2),(27,-1))
    ink.line(c,.92,14,2,(14,.14),(20,.14),(20,2))
    for j in range(3): ink.line(c,.82,34,-2.5+2*j,(41-(j%2)*2.3,-2.5+2*j))
    ink.poly('fffdef',45,2,(51,1.6),(49,-2.3))


def _felt():
    ink.poly('ac502c',-56,8,(-49,-8),(49,-8),(56,8),sw=1.8)
    ink.poly('ffc768',-54,7,(-48,-7.5),(48,-7.5),(54,7))
    ink.poly('0c4551',-50,6.2,(-45,-7),(45,-7),(50,6.2),sw=1.26)
    ink.poly('168567',-48,5.4,(-44,-5.8),(44,-5.8),(48,5.4))
    ink.poly('22a37a',-47,5.4,(-44,-4.1),(42,-4.1),(46,5.4))
    ink.line('f4cd7b',.7,-43,3.87,(-40,-3.46),(40,-3.46),(43,3.87),(-43,3.87))
    for x in [-37,37]:
        ink.poly('8eb86a',x-4,0,(x,-2.3),(x+4,0),(x,2.3))
    for x in [-51,51]: ink.oval('ffe6aa',x,3.5,1.1,.81)


def _board(f):
    depth,rim = _projection(f)
    # The local upper face recedes through edge-on, then reveals the blue side.
    # In the second half of the flip the opposite short edge faces the camera.
    def side():
        y=67+depth*(1 if rim>=0 else -1)
        h=abs(rim)
        ink.box('693632',-56,y-h,112,h*2,.68,1.7)
        ink.box('d47932',-54.8,y-.86*h,109.6,1.36*h,.38)
        ink.box('ffb34a',-48,y-.73*h,83,.57*h,.22)
        for x in (-50,50):
            ink.box('512c38',x-3,y-h,6,h*2,.3,.9)
            ink.box('97899a',x-2,y-.77*h,4,h*.73,.2)
            ink.box('fff4cc',x-1.8,y-.78*h,1.8,h*.5,.1)
    side()
    if abs(depth)>.07:
        ink.move(0,67-rim*(1 if depth>=0 else -1),0,1,abs(depth)/8)
        if depth>=0: _felt()
        else:
            ink.poly('ae5d38',-56,8,(-49,-8),(49,-8),(56,8),sw=1.77)
            _blueprint()
        ink.end()
    for x in (-53,53):
        ink.oval('bf692e',x,67,4.5,4.4,1.43)
        ink.oval('ffbc51',x-.67,66,3,2.6)
        ink.oval('68313a',x,67,1.7)
        ink.box('fff2aa',x-2,65,1.5,1.4)


def _card(x,y,angle,suit,w=1,h=1):
    if min(w,h)<.025: return
    ink.move(x,y,angle,w,h)
    ink.box('eccaa4',-7.5,-10.5,15,21,1.99,1.61)
    ink.box('fff6dc',-6.5,-9.68,13,18.4,1.05)
    ink.box('fffefa',-6.42,-9.33,12.05,12.9,1.4)
    if suit=='back':
        ink.box('9d293a',-5.55,-8.7,11.1,16.8,1.21)
        ink.box('e7493f',-4.41,-7.64,8.83,14.58,.91)
        ink.poly('ffda93',0,-5,(3.2,-.45),(0,3.8),(-3.2,-.45))
    else:
        red=suit in ('heart','diamond')
        tint='f33134' if red else '201932'
        ink.box(tint,-5.76,-8.48,1.8,2.38,.35)
        ink.box(tint,3.93,5.26,1.8,2.38,.35)
        if suit=='diamond':
            ink.poly(tint,0,-5.9,(4.55,0),(0,5.77),(-4.55,0))
        else:
            ink.move(0,-.5,0,1,1 if red else -1)
            ink.path(tint,[0,4.8,(-7.8,-1.3,-3.96,-7.15,0,-3.36),(4.2,-7.4,7.7,-1.4,0,4.8)])
            if not red: ink.poly(tint,-2,-5.47,(0,-2.19),(2,-5.47))
            ink.end()
    ink.end()


def _wrench(x,y,r,g):
    if g<.01: return
    ink.move(x,y,r,g,g)
    ink.line(edge,7.6,-15,0,(17,0))
    ink.line('8f8792',4.5,-15,0,(17,0))
    ink.line('ffedca',1.33,-13,-1.12,(13,-1.12))
    ink.oval('b4a69d',-15,0,4.51,4.41,1.65)
    ink.oval(edge,-15,0,1.92)
    ink.path('aea6a1',[12,0,(12,-6,17,-9.4,23,-7),(19,-2),(21,2.07),(26,2.2),(24,8,14,10,12,0)],1.7)
    ink.line('fff6d7',1.44,14,-1.56,(14.84,-4.1,17,-5))


def _mix(a,b,f):
    return {k:mix(val,b[k],f) for k,val in a.items()}


def _pose(who,clip,i):
    # x values are local untwisted hand sockets, nx nearest the viewer.
    rest = dict(nx=-25.4,ny=75.66,fx=27.4,fy=76.16,lean=0,dip=0,pitch=-3,look=0,
                gaze=0,brow=0,blink=0,mouth=0,smile=0,rim=0,point=0,active=0)
    at = lambda **kw: {**rest,'active':1,**kw}
    deal = {
        'dali':at(nx=-14,ny=65,fx=27,fy=65,lean=2,dip=.32,pitch=1.6,look=.53,gaze=-1.6,brow=-.18),
        'aliu':at(nx=-23,ny=57,fx=24,fy=57,lean=1.6,dip=1.05,pitch=1.3,look=.64,gaze=-3,brow=.18,smile=.49),
        'laojiao':at(nx=-31,ny=65,fx=34,fy=63,lean=5,dip=.64,pitch=2,look=.38,gaze=-.5,brow=.4,smile=.3),
    }[who]
    work = {
        'dali':at(nx=-22,ny=72,fx=26,fy=74,lean=-2,dip=0,pitch=-2.2,look=.08,gaze=-.2,brow=-.28),
        'aliu':at(nx=-23,ny=57,fx=24,fy=57,lean=-.26,dip=.92,pitch=-2,look=.02,gaze=-.35,brow=.27,smile=.8),
        'laojiao':at(nx=-15,ny=71,fx=36,fy=63,lean=4.1,dip=.29,pitch=-4.5,look=-.3,gaze=-2,brow=.78,point=.83),
    }[who]
    peeking = {
        'dali':at(nx=-20,ny=72,fx=28,fy=73,lean=1,dip=.63,pitch=1,look=.2,gaze=0,brow=.39),
        'aliu':at(nx=-22,ny=56,fx=26,fy=56,lean=1.1,dip=1.9,pitch=1,look=.35,gaze=-2,brow=.45),
        'laojiao':at(nx=-15,ny=72,fx=30,fy=58,lean=10,dip=2.1,pitch=1,look=-.26,gaze=-8.3,brow=1,point=.33),
    }[who]
    q=lambda *k: curve(i,*k)
    if clip=='open':
        p=_mix(rest,deal,ease(i/31))
        p['dip']+=q(0,0,6,1.9,17,-.32,25,.42,31,0)
        p['pitch']+=q(0,0,8,6,19,2,31,0)
        p['blink']=_arc(i,8)
        p['ny']-=q(5,0,21,5,31,0)
        p['fy']-=q(3,0,18,4,31,0)
    elif clip=='close':
        p=_mix(work,rest,ease(i/31))
        p['blink']=_arc(i,15)
        p['dip']+=q(0,0,10,.62,18,1.53,26,-.16,31,0)
        p['ny']-=q(0,0,7,3.6,30,0)
        p['fy']-=q(1,0,9,3.1,27,0)
    elif clip in ('deal','work'):
        p=(deal if clip=='deal' else work).copy()
        uid=['dali','aliu','laojiao'].index(who)
        theta=tau*i/lengths[clip]
        p['dip'] += .61*sin(theta*(1+uid%2))+.32*sin(2*theta)
        p['lean'] += sin(theta*(1+uid%2))*.57
        p['pitch'] += sin(theta*(2+uid%2))*1.25
        p['blink']=_arc(i,[74,26,98][uid])
        p['gaze']-=q(29+uid*14,0,34+uid*14,4.8,57+uid*14,4.65,66+uid*14,0)
        p['look']+=q(18+uid*16,0,25+uid*16,.28,44+uid*16,.22,56+uid*16,0)
        if who!='aliu':
            p['ny']+=1.1*sin(theta*(1+uid))
            p['fy']+=.61*sin(2*theta)
        if clip=='deal':
            if who=='aliu':
                p['fy']+=q(37,0,44,-4.1,50,.73,53,1.9,58,-.66,63,0)
                p['fx']+=q(37,0,44,2.1,51,-8,54,-7,63,0)
                p['pitch']+=q(35,0,44,-2.13,52,2.27,63,0)
            if who=='laojiao':
                p['brow']+=q(45,0,54,.36,85,.44,94,0)
                p['blink']=max(p['blink'],_arc(i,149))
    elif clip=='peek':
        shift={'dali':13,'aliu':17,'laojiao':0}[who]
        p=_mix(work,peeking,ease((i-shift)/(43-shift)))
        p['blink']=_arc(i,shift+8)
        if who=='laojiao':
            p['gaze']=q(0,-2,7,-.26,19,0,24,-8.8,40,-8.3)
            p['lean']+=q(0,0,6,-2.11,20,2.2,43,0)
            p['pitch']+=q(0,0,7,3,19,-2.1,43,0)
    elif clip=='resume':
        p=_mix(peeking,deal,ease(i/47))
        p['blink']=_arc(i,21)
        p['dip']+=q(0,0,9,1.11,13,-.41,20,.9,27,.26,47,0)
        p['pitch']+=q(0,0,8,3,19,-1.65,27,1.78,47,0)
        if who=='aliu':
            y=_sockets(clip,i)[0]
            y-=4*ease((y-63)/14)
            p['ny']=mix(p['ny'],y,ease(i/5)*(1-ease((i-19)/9)))
            p['fy']=mix(p['fy'],y,ease(i/6)*(1-ease((i-19)/12)))
        if who=='laojiao':
            p['nx']=q(0,-15,11,-19,23,-36,29,-37,47,-31)
            p['ny']=q(0,72,12,69,24,57,32,60,47,65)
    else:
        p=_mix(deal,work,ease(i/59))
        if who=='dali':
            p.update(nx=q(0,-14,7,-11,13,-10,22,-15,35,-17,46,-24,55,-21,67,-22),
                     ny=q(0,65,7,60,14,62,25,74,35,73,47,67,59,73,67,72),
                     fx=q(0,27,10,26,17,30,26,33,34,39,38,36,47,5,55,8,64,24,72,26),
                     fy=q(0,65,9,69,18,61,27,54,34,51,38,56,46,64,53,69,62,72,72,74),
                     lean=q(0,2,8,-.3,17,4.4,32,7.5,42,1,52,-2.8,67,-2),
                     dip=q(0,.32,8,1.92,17,.44,31,.09,37,1.47,49,2.11,60,-.2,75,0),
                     pitch=q(0,1.6,7,-4.7,15,4.6,28,-1.3,36,.04,48,6.65,61,-4.4,75,-2.2),
                     gaze=q(0,-1.6,5,0,29,0,39,-1.5,46,-6,57,-4,63,0,132,0,150,-.2),
                     look=q(0,.53,6,-.45,16,.22,26,.54,37,.6,45,.91,54,.8,60,-.16,138,.05,155,.08),
                     blink=max(_arc(i,13),_arc(i,50),_arc(i,105)),
                     brow=q(0,-.18,6,.93,29,.54,47,-.21,68,-.28),rim=q(5,0,10,.93,16,-.3,22,0,32,0,39,.58,49,0))
        elif who=='aliu':
            a,b=_sockets(clip,i)
            a-=4*ease((a-63)/14)
            b-=4*ease((b-63)/14)
            p.update(nx=q(0,-23,10,-25,16,-20,23,-30,36,-30,46,-29,57,-23),
                     ny=q(0,57,11,54,19,56,23,56,49,57),fx=q(0,24,10,27,14,23,20,-8,23,-11,29,10,34,23,50,24),
                     fy=q(0,57,8,51,13,57,17,60,20,60,24,54,30,56,52,57),
                     dip=q(0,1.05,9,-.49,19,2.25,25,1.24,33,2.31,42,1.28,48,1.74,60,.92),
                     pitch=q(0,1.3,8,-6,18,6.73,26,3,34,7.22,41,2,48,1,62,-2),
                     lean=q(0,1.6,10,1.45,20,-7.22,24,-5.17,35,-1.43,43,1.4,59,-.26),
                     gaze=q(0,-3,5,0,11,-1,15,-8.6,26,-8,33,-3.3,44,-4,54,-.35),
                     look=q(0,.64,5,-.36,11,.41,16,.86,34,.89,47,.62,56,.02),
                     blink=max(_arc(i,11),_arc(i,43),_arc(i,119)),
                     smile=q(0,.49,8,0,42,0,53,.57,65,.41,80,.8),rim=q(11,0,21,.77,26,.17,35,.72,42,-.52,48,.19,53,0))
            p['ny']=mix(p['ny'],a,ease((i-18)/6)*(1-ease((i-42)/12)))
            p['fy']=mix(p['fy'],b,ease((i-23)/10)*(1-ease((i-40)/11)))
        else:
            p.update(nx=q(0,-31,10,-33,18,-38,27,-36,44,-37,110,-37,116,-38,126,-41,137,-24,146,-15),
                     ny=q(0,65,11,63,21,53,30,57,43,53,82,53.3,108,54.6,115,54,123,49,130,63,141,73,151,71),
                     fx=q(0,34,6,39,11,42,14,42,19,34,25,23,36,26,41,32,49,41,58,39,110,39,124,36),
                     fy=q(0,63,5,48,7,49,11,56,13,56,18,50,25,56,34,61,42,54,49,62,58,61,112,61,126,63),
                     point=q(34,0,44,.54,49,1,68,.91,100,1,124,.83),
                     lean=q(0,5,5,2,12,9,19,.1,28,-1,42,1.2,50,6,65,4.9,106,4.8,122,-3,139,1.4,150,4.1),
                     dip=q(0,.64,6,-.35,12,2.61,18,.17,29,.57,41,.3,51,.69,105,.6,118,1.84,127,.21,142,1.99,151,.29),
                     pitch=q(0,2,5,-6,12,5.5,19,-7,32,-4,52,-7,82,-4,98,-1,110,-6,127,-8,141,4,153,-4.5),
                     gaze=q(0,-.5,5,-2.7,12,0,19,-4,66,-4,86,-4.6,93,-11.7,114,-11.9,129,-9.8,140,-2.4,153,-2),
                     look=q(0,.38,5,-.54,13,.47,19,-.38,45,-.25,83,-.12,93,.68,116,.71,136,.1,151,-.3),
                     brow=q(0,.4,6,1.01,12,-.06,22,1.09,80,.9,92,.62,114,1,130,.17,154,.78),
                     blink=max(_arc(i,13),_arc(i,87),_arc(i,138)),
                     smile=q(0,.3,6,0),mouth=q(1,0,5,.7,11,.1,21,.98,95,.8,104,1,120,.85,128,0),
                     rim=q(0,0,5,-.5,13,1.38,18,-.54,22,.67,31,0,120,0,131,.64,140,.06,154,0))
        # The beat at the table is deliberately long. Keep the cast alive while
        # their eyes seek the forgotten cards, without moving either planted hand.
        slow=ease((i-61)/9)*(1-ease((i-131)/24))
        n=['dali','aliu','laojiao'].index(who)
        p['dip']+=slow*sin(.061*i+n*1.5)*.59
        p['pitch']+=slow*sin(.086*i+n*1.3)*1.26
        if who!='laojiao':
            p['gaze']+=slow*q(75,0,80,-2.55,94,-2,99,.19,141,.19)
            p['look']+=slow*q(91,0,99,.22,118,.29,129,-.28)
    return p


def _joint(who,p):
    lean=p['lean']
    dip=p['dip']
    s,b=tap._stance(home,-.089*lean,dip,lean,p['active']*.17,
                    .69*lean,1.38*dip+.03*lean,p['pitch'])
    s.update(point=p['point'],look=p['look'],blink=p['blink'],brow=p['brow'],alert=p['gaze'],
             mouth=p['mouth'],smile=p['smile'],surprise=p['mouth'],helmet=p['rim'])
    for side,k in ((-1,'near'),(1,'far')):
        hand=b[k+'Hand'][0]
        dx,dy=40+p[k[0]+'x']-hand[0],p[k[0]+'y']-hand[1]
        # Elbows stay low while the arms fold across the chest. Mounting all
        # palm ornaments on the same end joint keeps the cards pinched.
        tap._arm(s,b,k,.47*dx+.22*lean,.24*dy+.58*dip-.12*abs(dx),dx,dy,0)
    return s,b


def _body(who,s,b):
    ink.move(-40,0)
    ink.arm(b,s,'far')
    behind=ease((b['nearHand'][0][0]-11)/13)*ease(s['point']*4) if who=='laojiao' else 0
    if behind: ink.arm(b,s,'near')
    for k in ('far','near'): ink.leg(b,s,k)
    ink.body(b,s)
    if behind<1:
        if behind:
            # Hide the sleeve progressively behind the moving side seam, never
            # blend an orange vest through a translucent white arm.
            ink.ctx.save()
            ink.ctx.clipRect(ink.sk.Rect.MakeLTRB(-48,18,43*(1-behind),102))
        ink.arm(b,s,'near')
        if behind: ink.ctx.restore()
    ink.face(b['head'][0],s)
    ink.end()


def _shadow():
    ink.oval('36201831',1,97,30,3.6)
    ink.oval('58201831',6,97,13,1.57)
    ink.oval('58201831',-15,98,13,1.57)


def _hand(who,k,x,y,point):
    # Fingers curl over the cards and the front edge of the reversible top.
    glove=who!='dali'
    base,lit,low=('ffe5b3','fff8da','c9906a') if glove else ('ffb470','ffd088','c2663b')
    ink.move(x,y,0,-1 if k=='near' else 1,1)
    ink.oval(base,0,.5,7.65,6.84,1.68)
    ink.oval(lit,-.2,-2,5.1,3.11)
    ink.oval(base,.36,.27,5.81,4.46)
    if point>0:
        tip=6.5+10.72*point
        ink.path(base,[3,-4.62,(tip-3,-4.76,tip+1,-3.2,tip+.11,1.03),
                       (tip,2.88,tip-1.67,3.63,tip-3.4,3.06),(4.68,1.93)],1.66)
        ink.line(base,4.3,3.42,-.63,(7,-.26))
        ink.line(lit,1.38,5,-2.64,(tip-2.5,-1.76))
    for j in (1,0,-1):
        ink.move(.98+j*3.99,2.29-abs(j)*.65,-6*j)
        d=5.65-.77*abs(j)
        ink.box(low,-2.14,-1.74,4.28,d+1.75,1.95,1.41)
        ink.box(base,-1.71,-2.06,3.42,d+.91,1.71)
        ink.box(lit,-1.14,-1.86,2.07,2.34,1.03)
        ink.end()
    ink.end()


def _hands(who,p,b):
    if p['active']<.01: return
    ink.ctx.saveLayerAlpha(None,round(255*ease(p['active']*2)))
    for k in ('near','far'):
        tuck=ease((-p['nx']-18)/8) if k=='near' and who=='laojiao' else 1
        if tuck==0: continue
        if tuck<1: ink.ctx.saveLayerAlpha(None,round(tuck*255))
        x,y=b[k+'Hand'][0]
        x-=40
        if who=='aliu':
            # The arm comes *over* the front lip during the downward sweep.
            # Follow the elbow while the wrist stays attached to its rail.
            ex,ey=b[k+'Arm'][0]
            fold=ease((y-57)/20)
            side=-1 if k=='near' else 1
            ex=mix(ex-40,side*36,fold)
            origin=(ex,mix(52.4,65.8,fold))
            h=ink.link(origin,(x,max(y,origin[1]+5)))
            if fold>.01:
                ink.ctx.saveLayerAlpha(None,round(255*ease(fold*2.8)))
                shoulder=(side*23,54)
                ink.line(edge,17.8,*shoulder,origin)
                ink.line('3b5381',14.3,*shoulder,origin)
                ink.line('506b9d',10.4,shoulder[0],53.2,(ex,origin[1]-1))
                ink.line('839dcc',2.12,shoulder[0]+1.1*side,50.44,(ex+.77*side,origin[1]-4))
                ink.ctx.restore()
            ink.line(edge,13.8,*origin,(x,y))
            ink.line('ce7445',10.9,*origin,(x,y))
            ink.line('ffb778',8.47,ex+.73,origin[1],(x+.36,y))
            ink.line('ffde94',1.91,ex+2.4,origin[1],(x+2.42,y-1))
            ink.move(*origin,h)
            ink.box('304370',-8.53,-1.09,17.06,6.64,2.21,1.54)
            ink.box('7995c1',-7.4,.31,14.8,3.19,1.43)
            ink.box('b1d4e9',-.67,.45,5.18,1.63,.66)
            ink.end()
        if who=='dali' and k=='far' and x<28:
            ink.ctx.saveLayerAlpha(None,round(255*ease((28-x)/9)))

            # The reaching wrist crosses the shirt in front of the far elbow.
            ex,ey=b[k+'Arm'][0]
            ink.line(edge,13.8,ex-40,ey,(x,y))
            ink.line('d48553',10.7,ex-40,ey,(x,y))
            ink.line(ink.SKIN,7.6,ex-40,ey-1,(x,y-1))
            ink.ctx.restore()
        _hand(who,k,x,y,p['point'] if k=='far' else 0)
        if tuck<1: ink.ctx.restore()
    ink.ctx.restore()


def _signs(who,i):
    if who=='laojiao':
        a=curve(i,0,0,5,1.1,11,.91,20,0)
        if a>0:
            ink.move(-31,22,4,a,a)
            for dx,dy,r in [(0,-3,-43),(-5.3,3.5,-71)]:
                ink.move(dx,dy,r)
                ink.path('3f9cec',[0,0,(-4,-6,-2,-10,0,-9.7),(4,-9.5,4,-6,0,0)],1.54)
                ink.box('a6eaff',-.4,-8,1.4,2.3,.57)
                ink.end()
            ink.end()
        a=curve(i,9,0,11,1,16,.65,21,0)
        if a>0:
            ink.move(50,57,0,a,a)
            ink.poly('ffdc63',0,-1,(2,-10),(4,-3),(10,-7),(7,0),(12,1),(5,4),(0,3),sw=1.42)
            ink.end()
    elif who=='dali':
        a=curve(i,2,0,8,1.07,11,.95,20,0)
        if a>0:
            ink.move(36,24,4,a,a)
            ink.poly('ffb719',-1,-2,(0,-12),(6,-10),(2,-2),sw=1.77)
            ink.poly('ff9811',5,1,(12,-5),(15,.1),(6.5,4),sw=1.71)
            ink.box('fff1a3',1,-10,2,3)
            ink.end()


def _dali(add,p,clip,i):
    fan=1 if clip=='deal' else 0
    tool=1 if clip in ('work','peek') else 0
    r=-39
    if clip=='caught':
        fan=1-ease((i-11)/12)
        tool=ease((i-28)/14)
        r=curve(i,28,-86,43,-27,51,-33,66,-39)
    if clip=='open': fan=ease((i-9)/14)
    if clip=='close': tool=1-ease((i-3)/16)
    if clip=='resume':
        tool=1-ease((i-1)/13)
        fan=ease((i-17)/12)
    if fan>0:
        def hand():
            for j,suit in enumerate(['back','back','back']):
                _card(p['nx']+(.5+6*(j-1))*fan,p['ny']-10*fan,17*(j-1)-8,suit,.82*fan,.84*fan)
        add('prop_daliFan',10,hand)
    if tool>0:
        add('prop_wrench',10,lambda:_wrench(p['nx'],p['ny'],r,tool))
    if clip=='caught' and 21<=i<53:
        # One card leaves the table. Dali's palm supersedes the ballistic
        # track on frame 35; then the pocket progressively swallows it.
        u=min(1,(i-21)/14)
        grab=_pose('dali','caught',35)
        x=mix(81,grab['fx'],u) if i<35 else p['fx']
        y=mix(64.5,grab['fy']-5,u)-11*sin(pi*u) if i<35 else p['fy']-5
        k=1-ease((i-44)/9)
        angle=curve(i,21,-16,35,179,38,180,49,150)
        h=curve(i,21,.34,29,.82,35,.78)
        add('prop_flying',10,lambda:_card(x,y,angle,'diamond',.81*k,h*k))


def _captain(add,p,s,b,clip,i):
    pair=1 if clip=='deal' else 0
    split=0
    if clip=='open': pair=ease((i-10)/13)
    if clip=='caught':
        pair=1-ease((i-129)/10)
        split=ease((i-118)/19)
    if clip in ('work','peek'): split=1
    if clip=='resume':
        pair=ease((i-12)/12)
        split=1-ease((i-3)/20)
    if clip=='close': split=1-ease((i-1)/13)
    x,y=p['nx'],p['ny']
    z=2 if (clip=='caught' and i>=129) or (clip=='resume' and i<17) else 8
    if pair>0:
        add('prop_spade',z,lambda:_card(x-7*pair,y-11*pair,-18,'spade',pair,pair))
        add('normal_heart',z+1,lambda:_card(x+5*pair,y-14*pair,8,'heart',pair,pair))
    if pair+split>0:
        angle=radians(s['pitch'])
        # The third heart settles against a socket on the visor. Its motion
        # follows both the head tilt and the small, independent helmet bounce.
        u,v=-15, -6+s['helmet']
        hx=b['head'][0][0]-40+u*cos(angle)-v*sin(angle)
        hy=b['head'][0][1]+u*sin(angle)+v*cos(angle)
        gx=mix(x+5*pair,hx,split)-4*sin(pi*split)
        gy=mix(y-14*pair,hy,split)-13*sin(pi*split)
        scale=pair*(1-split)+split*.87
        if clip=='resume': scale=max(scale,.87)
        if clip=='close': gx,gy=hx,hy
        add('bonus_heart',z+1 if split<.03 else 14,
            lambda:_card(gx,gy,mix(8,s['pitch']+18,split)+21*sin(pi*split),'heart',scale,scale))


def _table(add,clip,i):
    # Feet never move, even in the half-turn when only the edge is visible.
    alpha=1
    if clip=='open': alpha=ease(i/14)
    elif clip=='close': alpha=1-ease((i-10)/15)
    def faded(draw):
        if alpha==1: return draw()
        ink.ctx.saveLayerAlpha(None,round(alpha*255))
        draw()
        ink.ctx.restore()
    if alpha>0:
        add('prop_legs',6,lambda:faded(_table_legs))
        add('prop_board',7,lambda:faded(lambda:_board(_timing(clip,i))))
    stack=1 if clip=='deal' else 0
    if clip=='open': stack=ease((i-15)/11)
    if clip=='caught': stack=1-ease((i-14)/7)
    if clip=='resume': stack=ease((i-22)/11)
    if stack:
        def pile():
            ink.move(-8*(1-stack),0)
            for dx,dy,a,suit in ((-12,63,11,'back'),(-10,63,-10,'spade'),(5,65,2,'heart')):
                _card(dx,dy,a,suit,.94*stack,.38*stack)
            ink.end()
        add('prop_scatter',8,pile)
    if clip=='deal' and 38<=i<=62:
        grip=_pose('aliu',clip,i)
        t=ease((i-49)/9)
        scale=ease((i-38)/5)*(1-ease((i-58)/4))
        x=mix(grip['fx']-4,5,t)
        y=mix(grip['fy']+4,65,t)-3.1*sin(pi*t)
        add('prop_play',9,lambda:_card(x,y,mix(-18,2,t),'heart',.94*scale,.4*scale))


def layers(who,clip,i):
    assert 0 <= i < lengths[clip]
    parts={}
    def add(name,z,draw):
        def paint():
            if who=='laojiao':
                ink.move(0,0,0,-1,1)
                draw()
                ink.end()
            else: draw()
        width=170 if name=='prop_flying' else 132
        image=ink.render(width,-66,paint)
        crop=image.getbbox()
        if crop:
            assert crop[0]>0 and crop[2]<2*width and crop[1]>0 and crop[3]<204,(name,clip,i,crop)
            parts[name]=image.crop(crop),centres[who]-66+crop[0]*.5,crop[1]*.5,z
    if who=='props':
        _table(add,clip,i)
        return parts
    p=_pose(who,clip,i)
    s,b=_joint(who,p)
    add('prop_shadow_'+who,1,_shadow)
    add(who,3 if who=='aliu' else 4,lambda:_body(who,s,b))
    add(who+'_hands',12 if who=='aliu' else 13,lambda:_hands(who,p,b))
    if who=='dali': _dali(add,p,clip,i)
    if who=='laojiao': _captain(add,p,s,b,clip,i)
    if clip=='caught' and i<22: add('prop_fx_'+who,16,lambda:_signs(who,i))
    return parts


def sample():
    from archive import res
    res.mkdir(parents=True,exist_ok=True)
    shots=[('open',0),('deal',0),('deal',48),('caught',11),('caught',21),('caught',32),
           ('caught',35),('caught',44),('caught',56),('caught',93),('caught',126),('caught',143),
           ('work',0),('peek',43),('resume',10),('resume',27)]
    grid=Image.new('RGB',(612*2,204*(len(shots)//2)))
    for n,(clip,i) in enumerate(shots):
        sprites={}
        for who in centres:
            identities.install('dali' if who=='props' else who)
            sprites.update(layers(who,clip,i))
        canvas=Image.new('RGBA',(612,204),['#faf0d8','#262c42'][(n+n//2)%2])
        for key,(im,x,y,z) in sorted(sprites.items(),key=lambda kv:kv[1][-1]):
            if key.startswith('normal_')==(n>=10) and key.startswith(('normal_','bonus_')): continue
            canvas.alpha_composite(im,(round(x*2),round(y*2)))
        grid.paste(canvas,(n%2*612,n//2*204))
    grid.save(res/'三人牌局.png')
    closeups=[('caught',i) for i in (53,90,112,122,126,130,134,138,144,155)]+[('work',12),('peek',35)]
    grid=Image.new('RGB',(4*240,3*204))
    identities.install('laojiao')
    for n,(clip,i) in enumerate(closeups):
        canvas=Image.new('RGBA',(240,204),['#faf0d8','#262c42'][(n+n//4)%2])
        for name,(tile,x,y,z) in sorted(layers('laojiao',clip,i).items(),key=lambda kv:kv[1][-1]):
            if name.startswith('normal_'): continue
            canvas.alpha_composite(tile,(round(x*2)-372,round(y*2)))
        grid.paste(canvas,(n%4*240,n//4*204))
    grid.save(res/'帽檐红心.png')


if __name__=='__main__': sample()
