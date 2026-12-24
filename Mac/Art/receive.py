"""Receiving end of the three visits. Positive y down, unreflected stage points.
Run once per skin with the same dependencies as toys.py.
"""
import sys
from math import sin,pi
from archive import res,Bank,dump
import identities, handoff, tap, pickup, cards
import forge, gum, glider
import ink as p
from performance import ease,mix,curve

CUE=30
LENGTH={'dali':142,'aliu':144,'laojiao':149}
PEAK={'dali':62,'aliu':56,'laojiao':51}
SOCKET={'dali':(57,-7,146),'aliu':(80,42,0),'laojiao':(73,39,0)}


def _pulse(i,at,up=3,down=5):
    return curve(i,at-up,0,at,1,at+down,0)


def _head(s,b,u,v):
    x,y=b['head'][0]
    dx,dy=glider._roll(u,v,s['pitch'])
    return x+dx,y+dy


def _base(lean,dip,pitch,shrug):
    s,b=tap._stance(cards.home,-.12*lean,dip,lean,shrug,.72*lean,1.13*dip,pitch)
    s.update(turn=.031*lean,sway=-.034*lean,shade=0,spread=0,gasp=0)
    return s,b


def _arms(s,b,near,far):
    for k,arm in [('near',near),('far',far)]:
        x,y=b[k+'Hand'][0]
        ex,ey,u,v,a=arm
        tap._arm(s,b,k,ex,ey,u-x,v-y,a)


def _dali(i):
    # An inquisitive glance, an involuntary deep nod, a deliberate flick
    # of the helmet. The hands stay clear until the plane starts to slide.
    c=lambda *v:curve(i,*v)
    lean=c(0,0,12,-2,21,-5,30,-2,35,9,42,-4,50,1,59,-6,71,-8,
           77,-12,82,10,88,6,96,-1,105,4,117,7,125,-3,135,2,141,0)
    dip=c(0,0,11,.52,21,-.58,30,.39,35,6.83,42,1.34,49,3,56,1,71,.1,
          77,3.1,81,-1.06,86,3.62,94,1.32,105,2.81,112,.62,125,3.16,136,-.18,141,0)
    pitch=c(0,-3,9,-4,22,-13,30,-5,36,11,43,-8,51,-3,60,-11,70,-13,77,-16,
            82,10,87,7,95,-4,105,3,113,1,125,9,136,-5,141,-3)
    s,b=_base(lean,dip,pitch,c(0,0,19,.65,35,2.23,53,.12,76,1.92,88,.2,140,0))
    s.update(look=c(0,0,6,-.34,28,-.46,36,.18,43,-.52,76,-.43,83,-.25,94,-.09,
                    106,.68,125,.89,140,0),
             alert=c(0,0,9,-1.77,26,-4,37,-5.6,49,-6,65,-8.2,72,-5.6,84,-1.33,
                     96,-.38,113,-.43,125,-7,135,-.15,141,0),
             brow=c(0,0,13,1.13,29,.57,35,-1,43,1.1,58,.75,71,-.49,78,-1.11,
                    87,.11,100,1.03,111,.64,125,-.21,136,.27,141,0),
             blink=max(_pulse(i,t) for t in (13,34,51,82,106,126)),
             helmet=c(29,0,33,2.82,38,-1.32,43,.28,49,1.1,54,-.4,62,0,78,-1.1,
                      84,1.27,90,-.57,97,0,123,.34,130,0),
             cross=c(37,0,47,.69,56,.72,62,1,70,.92,78,0),
             mouth=c(72,0,80,.64,88,0),smile=c(99,0,113,.76,131,.57,141,0),
             gasp=c(28,0,34,.7,43,.29,48,0),
             palm=c(82,0,96,1,125,1,137,0))
    brace=c(21,0,34,1,48,.31,65,.28,78,.68,86,1,98,.4,118,.39,126,.78,141,0)
    x=c(0,67.4,24,65,35,75,44,69,61,67,78,64,86,71,97,81,104,81,111,78,
        120,63,126,43,131,51,139,67.1,141,67.4)
    y=c(0,76.16,25,74,36,65,47,71,71,75,79,72,89,63,98,54,103,55,107,60,
        114,54,121,59,126,69,134,73,141,76.16)
    _arms(s,b,(-5*brace,-4.2*brace+.6*dip,14.6-6.1*brace+14*_pulse(i,125,17,15),
               75.66-11*brace+.64*dip,-31*brace),
          (.49*(x-67.4)+.17*lean,.24*(y-76.16)+.6*dip,x,y,11*brace))
    return s,b


def _plane(i,s,b):
    c=lambda *v:curve(i,*v)
    # Keep the nose on the enamel as it yields. After the little rebound
    # the wing rests on the raised centre rib, moving with the helmet.
    if i<=34:
        x,y=_head(s,b,1,-26.4+s['helmet'])
        angle=c(30,146,34,154)
        dx,dy=glider._roll(19,0,angle)
        u=ease((i-30)/3)
        return mix(57,x-dx,u),mix(-7,y-dy,u),angle,1
    if i<=80:
        x,y=_head(s,b,c(34,4,51,-1,69,-1,77,1,80,3),-31.1+s['helmet'])
        a=s['pitch']+c(34,148,42,186,51,166,56,169,61,166,80,166)
        if i<=51:
            t=(i-34)/17
            root=_plane(34,*_dali(34))
            x=mix(root[0],x,t)
            y=mix(root[1],y,t)-4*13.4*t*(1-t)
            a=mix(root[2],a,ease(t))+15*sin(pi*t)
        return x,y,a,1
    u,v=b['farHand'][0]
    k=c(104,1,111,.97,118,.78,129,0)
    angle=c(80,172,87,207,97,182,104,168,108,157,114,171,124,183,129,180)
    if i<104:
        x,y,a,_=_plane(80,*_dali(80))
        t=(i-80)/24
        return mix(x,81,t)+19*sin(t*pi),mix(y,43.6,t)-4*23.2*t*(1-t),angle+(a-172)*(1-ease(t*3)),1
    return u,v-11.4*k,angle,k


def _aliu(i):
    # The far palm absorbs the arrival, tosses the star once, then tips
    # it into the mouth. Its light returns in the two different eye sockets.
    c=lambda *v:curve(i,*v)
    lean=c(0,0,12,-4,24,5,30,3,36,9,43,-6,57,-11,69,3,74,6,82,2,
           93,-8,99,-10,105,2,111,8,119,-4,128,-1,137,2,143,0)
    dip=c(0,0,12,.88,23,-.23,30,.19,36,4.75,43,-.79,50,.45,58,-.19,68,1.12,
          73,3.9,82,.13,97,-.29,102,1.71,108,5.1,116,-.93,124,1.22,132,.44,143,0)
    pitch=c(0,-3,10,-7,23,-4,32,.38,37,6,46,-12,57,-14,70,2,74,5,82,-1,93,-14,98,-17,
            109,9,116,-9,126,-5,137,1,143,-3)
    s,b=_base(lean,dip,pitch,c(0,0,20,1,36,2.1,47,.74,74,1.43,99,.1,111,2.1,133,0))
    s.update(look=c(0,0,13,-.21,29,.68,35,.74,44,-.24,58,-.34,71,.75,79,.51,91,.12,
                    101,.58,111,.53,119,-.07,131,.12,143,0),
             alert=c(0,0,9,-1,29,-.14,37,-.27,53,-2.43,68,-.3,80,-.01,99,-3.2,114,-4.2,138,0),
             brow=c(0,0,12,.83,29,1.16,36,.28,43,1.24,56,1.48,74,.87,89,.44,98,1.12,
                    110,-.93,117,1.37,130,.85,143,0),
             blink=max(_pulse(i,t) for t in (12,35,73,102,109,134)),
             smile=c(0,0,14,.8,31,.54,51,.96,59,1,82,.74,91,.04,101,0,112,0,121,1,131,.87,143,0),
             gasp=c(39,0,48,.36,59,.28,70,0,82,0,93,1,97,.79,101,0),
             helmet=c(0,0,32,0,36,.93,43,-.54,52,0,74,.85,79,0,97,-.34,109,1.43,116,-1.1,124,.43,135,0),
             stars=c(42,0,49,.79,54,.68,64,0,110,0,117,1.08,122,.94,129,.8,135,0),
             palm=c(10,0,21,.93,29,1,96,1,108,.51,117,0))
    x=c(0,67.4,9,64,22,78,30,80,36,77,43,82,53,78,61,80,69,81,73,82,
        82,78,90,72,97,64,103,69,112,74,120,73,129,65,143,67.4)
    y=c(0,76.16,10,70,23,57.2,30,57,35,65,42,49,54,60,63,57,69,57,73,63,
        82,54,93,41,99,43,109,64,117,61,124,69,143,76.16)
    near=c(7,0,23,.55,37,.4,49,.75,61,.67,73,.48,83,.77,95,.91,109,.4,118,1,128,.88,143,0)
    _arms(s,b,(3*near+.13*lean,-2*near+dip*.54,14.6+17*near,75.66-15*near,-53*near),
          (.43*(x-67.4)+.16*lean,.37*(y-76.16)+.51*dip,x,y,25*s['palm']))
    return s,b


def _star(i,s,b):
    c=lambda *v:curve(i,*v)
    x,y=b['farHand'][0]
    k=c(75,1,82,.92,89,.69,94,.37,99,0)
    squash=c(30,0,33,.19,38,0,41,-.08,48,0,67,-.05,71,.19,77,0)
    angle=c(30,0,36,-11,41,8,54,18,64,-10,70,2,76,-5,83,9,97,-37)
    if 41<i<69:
        t=(i-41)/28
        origin=_aliu(41)[1]['farHand'][0]
        x=mix(origin[0],81,t)+6*sin(pi*t)
        y=mix(origin[1],57,t)-4*42*t*(1-t)
    y-=15*k
    if i>=79:
        u,v=_head(s,b,12,14)
        t=ease((i-79)/19)
        x=mix(x,u,t)
        y=mix(y,v,t)-3.43*sin(pi*t)
    return x,y,angle,k*(1+.57*squash),k*(1-squash)


def _foreman(i):
    # The moustache is the sticky anchor. He loses the first tug, braces
    # the shoulder, pulls again and winds the recoil up into a wad.
    c=lambda *v:curve(i,*v)
    lean=c(0,0,9,-4,24,6,29,5,36,-13,43,-9,52,1,66,4,75,8,86,3,92,8,
           103,12,108,-8,117,-5,126,6,136,-2,148,0)
    dip=c(0,0,13,.44,23,1.6,30,.3,36,3.42,43,.32,52,2.32,66,1.27,
          77,3.23,85,.87,95,1.92,103,2.9,109,4.75,116,.03,125,2.5,136,-.21,148,0)
    pitch=c(0,-3,13,-9,25,1,30,-1,37,-12,46,1,54,6,62,3,74,8,84,1,92,4,
            102,7,109,-8,118,3,126,7,136,-5,148,-3)
    s,b=_base(lean,dip,pitch,c(0,0,25,.6,36,3.4,52,1.12,71,.8,102,2.61,115,.31,147,0))
    s.update(look=c(0,0,16,-.28,28,.36,34,.41,48,.87,62,.77,80,.91,99,.81,107,.59,
                    115,.67,125,.89,135,.05,148,0),
             alert=c(0,0,22,-.22,32,-.71,48,-3.31,61,-6.81,71,-4.7,89,-8.12,103,-9.27,
                     115,-11.01,126,-8,135,-.26,148,0),
             blink=max(c(28,0,34,1,43,1,49,.18,55,0),_pulse(i,62),_pulse(i,107),_pulse(i,127)),
             brow=c(0,0,14,.44,27,-.21,37,1.07,53,.82,63,-.75,81,-.4,102,-1.13,110,.54,120,-.28,138,-1,148,0),
             helmet=c(0,0,31,0,37,1.58,43,-.87,48,.24,59,0,91,.18,106,-.7,110,1.26,115,-.42,126,.36,142,0),
             mouth=c(66,0,85,.52,93,.13,103,1,114,0),gasp=c(25,0,36,.93,56,.59,67,0,109,.12,119,0),
             pinch=c(55,0,70,1,120,1,136,0))
    lipx,lipy=_head(s,b,12+1.25*s['turn'],10.42)
    take=c(55,0,72,1,75,1,85,.68,92,.93,103,.12,110,0)
    x=c(0,14.6,26,15,37,8,54,14,65,26,82,15,93,14,105,9,111,7,118,16,128,34,135,24,148,14.6)
    y=c(0,75.66,28,73,37,55,49,70,61,64,72,48,84,57,92,47,105,56,110,54,118,62,
        129,71,142,77,148,75.66)
    x=mix(x,lipx-10,take)
    y=mix(y,lipy+7,take)
    reach=s['pinch']
    jolt=c(16,0,30,.29,37,1,51,.39,64,.25,93,.41,106,.91,121,.21,148,0)
    _arms(s,b,(.34*(x-14.6)+4*reach,.25*(y-75.66)+4*reach,x,y,-44*reach),
          (5*jolt,-6*jolt+.67*dip,67.4+11*jolt,76.16-20*jolt,21*jolt))
    return s,b


def _eyes(who,s,b):
    # Replace the pupils only. The eyelids and rigid head are drawn normally.
    cross=s.get('cross',0)
    stars=s.get('stars',0)
    if max(cross,stars)<=0:return
    p.move(*b['head'][0],s['pitch'])
    for d,x,y,w in [(-1,.25,1.36,1),(1,18.55,.04,.8)]:
        p.move(x+1.25*s['turn'],y,0,w,1-.91*s['blink'])
        if who=='dali':
            g=4.25-1.03*s['look']+.64*s['alert']
            u=mix(g,-d*3.66,cross)
            v=-.72+3.26*s['look']
            p.oval(p.INK,u,v,2.05,2.34)
            p.box('fffdec',u-.15,v-1.86,.86,.83)
        else:
            p.ctx.saveLayerAlpha(None,round(255*ease(stars/.38)))
            p.move(0,.43,0,1,.88)
            p.oval('fffad6',0,0,7.5,3.1+2.04*stars,1.26)
            u=3*(1-min(stars,1))
            p.oval(p.INK,u,.18,1.91,1.79)
            p.move(u,0,9*d*stars,stars,stars)
            p.poly('ffc01e',0,-5.67,(1.87,-1.93),(6,-1.82),(2.64,.86),(3.6,4.92),
                   (0,2.91),(-3.77,4.92),(-2.62,1.01),(-6,-1.82),(-1.96,-1.92),sw=1.31)
            p.line('ffffc5',1.33,-1.65,-1.74,(0,-2.8))
            p.end()
            p.end()
            p.ctx.restore()
        p.end()
    p.end()


def _overlay(who,s,b):
    if who=='laojiao':
        k=s['pinch']
        x,y=b['nearHand'][0]
        ex,ey=b['nearArm'][0]
        if k<=0:return
        p.ctx.saveLayerAlpha(None,round(255*ease(k*2)))
        for c,w in [(p.INK,13.52),('c46c39',10.79),('ffb76c',9.47)]:
            p.line(c,w,ex,ey,(x,y))
        p.move(x,y,-26*k)
        p.oval('d97245',0,0,7.85,8.21,1.43)
        p.oval('ffb56c',.14,-.39,7.1,6.95)
        for j in range(3):
            p.box('c4673b',-5.6+3.69*j,-1,4,6.8-.47*j,1.73,1.1)
            p.box('ffbd77',-5.3+3.69*j,-1.41,3.37,6.1-.57*j,1.41)
        p.oval('ffcb86',3,-2.93,4.36,3.21,1.25)
        p.line('ffe4a8',1.13,3.09,-4.03,(5,-3.23))
        p.end()
        p.ctx.restore()
    elif s['palm']>0:
        p.ctx.saveLayerAlpha(None,round(255*s['palm']))
        forge._palm(s,b,139)
        p.ctx.restore()


def _body(who,s,b):
    split=who=='dali' and s['cross']>0
    pickup.draw(p,b,dict(s,pupil=not split))
    _eyes(who,s,b)


def _bubble(i):
    x,y,r=SOCKET['laojiao']
    t=i-30
    phase=100+t
    sway=sin((phase-69)*.16)
    squash=ease(t/5)
    p.move(x-14*squash,y+1.6*squash,r,1-.55*squash,1+.37*squash)
    gum._bubble(phase,(-.91*14,14*(.37+.053*sway)),14)
    p.end()


def _goo(i,s,b):
    c=lambda *v:curve(i,*v)
    x,y=_head(s,b,12+1.25*s['turn'],10.84+.52*s['brow'])
    u,v=b['nearHand'][0]
    u+=6.45
    v-=7.52
    k=c(33,0,37,1.13,44,.92,53,1,75,1,85,.84,93,.97,102,.56,106,0)
    if 72<i<111:
        grip=c(72,0,79,1,101,1,106,.47,111,0)
        z=ease((i-104)/7)
        ax=mix(x,u,z)
        ay=mix(y,v,z)
        mid=((ax+u)/2,(ay+v)/2+4.6*sin(pi*grip)+1.7)
        p.line('81324e',6.1*grip+1.39,u,v,(*mid,ax,ay))
        p.line('fa659d',6.1*grip,u,v,(*mid,ax,ay))
        p.line('ffeaf4',1.23*grip,u,v-1,(mid[0],mid[1]-2,ax,ay-1.42))
    if i>=73:
        gum._gum(u,v,c(73,0,84,.58,92,.4,107,.94,116,.77,124,.42,131,0))
    if k<=0:return
    p.move(x,y,s['pitch']+c(33,-10,40,7,46,-3,57,2,86,-3,94,4,106,-6),k,k)
    # Pink moustache, with hanging drips and the original dark tips visible.
    p.path('ca376f',[-18,-4,(-10,-12,-3,-7,0,-5),(8,-10,15,-6,19,.82),
                     (21,5,15,.63,15,7),(15,13,11,13,10,8),(10,4,7,3,5,5),
                     (3,9,-5,5,-6,4),(-9,3,-9,12,-13,10),(-16,9,-12,3,-15,3),
                     (-21,6,-19,1,-18,-4)],1.38,'671c4c')
    p.poly('ff77a9',-17,-3,(-9,-10,-4,-6,0,-4),(8,-9,14,-4,18,1),
           (11,-3,13,10,12,8),(10,.45,7,1,3,4),(-4,4,-5,1,-8,2),
           (-14,3,-10,9,-13,8),(-12,1,-14,.93,-17,2))
    p.line('ffdfeb',1.77,-14,-3,(-11,-6,-7,-5,-5,-4))
    p.oval('fff5df',-3,-3,.97,1.01)
    p.line('ffdfeb',1.17,5,-4,(8,-5,12,-3))
    p.end()


def _effects(who,i,s,b):
    if who=='laojiao':
        x,y=_head(s,b,12,11)
        if 34<i<52:gum._burst(i+96,(x-9,y))
        if 103<i<115:
            u=b['nearHand'][0]
            f=_pulse(i,108,5,7)
            p.move(u[0]-5,u[1]-14,0,f,f)
            p.poly('ffdd62',-8,2,(-12,-4),(-7,-3),(-7,-11),(0,-6),(2,-10),(4,-2),sw=1.16)
            p.end()
    elif who=='aliu':
        for j,(x,y,t) in enumerate(((75,-7,52),(102,-4,58),(94,18,61),
                                    (72,12,114),(18,9,118),(82,31,122))):
            forge._glint(x,y+.31*(i-t),(.93 if j%2 else 1.15)*_pulse(i,t,6,9))


def pose(who,i):
    return {'dali':_dali,'aliu':_aliu,'laojiao':_foreman}[who](i)


def layers(who,i):
    s,b=pose(who,i)
    out={}
    def add(name,z,fn,top=0):
        def paint():
            p.move(0,-top)
            fn()
            p.end()
        im=p.render(140,-24,paint)
        rect=im.getbbox()
        if not rect:return
        l,t,r,d=rect
        assert l>0 and t>0 and r<272 and d<204,(name,i,rect)
        x=l/2-24
        y=t/2+top
        assert x>-24 and r/2-24<112 and y>-64 and d/2+top<=101,(name,i,x,y,r/2-24,d/2+top)
        out[name]=im.crop(rect),x,y,z
    add('prop_'+who+'Shadow',1,lambda:forge._shadow(b))
    add(who,3,lambda:_body(who,s,b),-1)
    if who=='dali' and 30<=i<129:
        x,y,a,k=_plane(i,s,b)
        def plane():
            p.move(x,y,a,k,k)
            glider._fold(100,(0,0,0))
            p.end()
        add('prop_glider',7,plane,-42 if i<99 else -1)
    if who=='aliu' and 30<=i<99:
        at=_star(i,s,b)
        add('prop_star',7,lambda:forge._star(i+70,False,at),-32)
    if who=='laojiao':
        if i==CUE:
            # Use exactly the same sub-pixel origin as the courier's
            # translucent cel, so even the glossy rim matches on the cut.
            def bubble():
                p.move(0,26)
                gum._bubble(100,(-.91*14,14*(.37+.053*sin(31*.16))),14)
                p.end()
            cel=p.render(52,-26,bubble)
            rect=cel.getbbox()
            x,y,_=SOCKET['laojiao']
            out['prop_bubble']=cel.crop(rect),x-26+rect[0]/2,y-26+rect[1]/2,7
        if 30<i<36:add('prop_bubble',7,lambda:_bubble(i))
        if 33<i<131:add('prop_gum',7,lambda:_goo(i,s,b))
    if s.get('palm',0)>0 or s.get('pinch',0)>0:
        add(who+'_hand',6 if who!='laojiao' else 8,lambda:_overlay(who,s,b))
    if who=='laojiao' and 34<i<115 or who=='aliu' and 45<i<131:
        add('fx_reaction',9,lambda:_effects(who,i,s,b),-4 if who=='laojiao' else -20)
    return out


def _hands(b):
    return [round(2*a) for k in ('nearHand','farHand') for a in b[k][0]]


def pack(skin):
    who='dali' if skin=='night' else skin
    identities.install(who)
    if skin=='night':identities.night.night_shift()
    folder=res/'Visits'/skin/'catch'
    bank=Bank(folder)
    poses=Bank(folder/'Pickup')
    pickup_frames=pickup.clips(cards.home)['pickup']
    frames=[]
    recoveries=[]
    for i in range(LENGTH[who]):
        pieces=[]
        for name,(image,x,y,z) in layers(who,i).items():
            pieces.append(dict(name=name,id=bank.add(image,True),x=round(x*2),y=round(y*2),z=z))
        frames.append(pieces)
        start=pose(who,i)
        steps=[]
        for n in range(1,9):
            s,b=handoff.transition(start,pickup_frames[n],n)
            body=handoff.render(poses,who,3,lambda:_body(who,s,b))
            assert body,(skin,i,n)
            parts=[body]
            if s.get('palm',0)>0 or s.get('pinch',0)>0:
                hand=handoff.render(poses,who+'_hand',6 if who!='laojiao' else 8,lambda:_overlay(who,s,b))
                if hand:parts.append(hand)
            steps.append(dict(parts=parts,hands=_hands(b)))
        recoveries.append(dict(start=_hands(start[1]),steps=steps))
    bank.close()
    poses.close()
    assert frames[0]==frames[-1],skin
    for i,row in enumerate(frames):
        active=[p for p in row if p['name'].startswith('prop_') and 'Shadow' not in p['name']]
        if i<=CUE:assert bool(active)==(i==CUE)
    dump(folder/'tracks.json',dict(ordinary=frames,encore=frames))
    dump(folder/'Pickup'/'tracks.json',dict(ordinary=recoveries,encore=recoveries))
    dump(folder/'timing.json',dict(branch=CUE-1,peak=PEAK[who]))
    x,y,a=SOCKET[who]
    dump(folder/'socket.json',dict(x=float(x),y=float(y),angle=float(a),scale=1.0,cue=CUE))


if __name__=='__main__':
    for name in sys.argv[1:] or ['dali','night','aliu','laojiao']:
        pack(name)
