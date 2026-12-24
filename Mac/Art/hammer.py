"""The nail stays put. Three strikes finally send the foreman's hard hat flying.
All joints and prop sockets are in stage points, +y down, at 60 Hz.
"""
from math import sin, cos, radians, pi, floor
import cards
import ink as p
import tap
from performance import curve, ease, mix

LENGTH = 234
HITS = (55,94,137)
NAIL_X = 111
WOOD_Y = 78
HEAD = 12
SHAFT = 42
INK = p.INK


def _pulse(i,at,rise,fall):
    return curve(i,at-rise,0,at,1,at+fall,0)


def _shock(i,lag):
    return sum(f*_pulse(i,at+lag,3,7) for at,f in zip(HITS,(.53,.71,1)))


def _nail(i):
    # The crown remains under the striking face throughout penetration.
    return 60.5+sum(depth*ease((i-at)/2) for at,depth in zip(HITS,(3.71,4.89,7.61)))


def _swing(i):
    def c(*v):return curve(i,*v)
    g=ease((i-9)/15)*(1-ease((i-195)/17))
    angle=c(8,-150,26,-89,34,-98,43,-119,48,-100,53,-38,55,-12,57,-12,
            63,-37,66,-34,75,-76,82,-127,86,-114,91,-55,93,-27,94,-12,
            96,-12,102,-39,106,-34,115,-81,124,-139,128,-128,132,-91,
            135,-46,136,-30,137,-12,191,-12,199,-43,209,-128,214,-142)
    # The sledge pivots around the lower knuckles. Angle and wrist arc
    # share an exact end condition with the independent nail.
    a=radians(angle)
    stop=NAIL_X-cards.centres['dali']-SHAFT*cos(radians(12))
    x=c(0,-25.4,8,-20.7,17,-14,27,-1,35,-4,43,-12.5,49,-7.7,55,stop,
        57,stop,64,3,67,5,76,-2,82,-13,87,-10,94,stop,96,stop,
        103,2,108,4,116,-5,124,-10,129,-9,134,2,137,stop,191,stop,
        200,2,209,-19,216,-22,225,-18,233,-25.4)
    y=_nail(i)-HEAD+SHAFT*sin(radians(12))
    h=c(0,75.66,9,79,17,73,27,60,35,53,43,49,48,43,52,48,55,y,57,y,
        64,54,67,57,74,53,82,46,87,41,91,49,94,y,96,y,102,56,
        108,60,116,54,124,43,129,39,132,43,135,54,137,y,191,y,
        197,63,204,63,211,73,219,67,226,69,233,75.66)
    if 55<=i<=57 or 94<=i<=96 or 137<=i<=191:
        h=y
    return x,h,a,g


def _dali(i):
    def c(*v):return curve(i,*v)
    x,y,a,g=_swing(i)
    prep=c(1,0,14,1,202,1,231,0)
    grasp=ease((i-4)/14)*(1-ease((i-202)/14))
    recoil=_shock(i,2)
    lean=c(0,0,12,-4,28,1,43,-10,50,-2,56,9,65,4,82,-12,89,-5,
           95,11,104,5,113,2,125,-15,131,-9,138,14,147,10,
           158,5,184,6,194,8,205,-4,216,3,226,-1,233,0)
    drop=c(0,0,9,3.26,24,.54,42,-.81,55,2.26,63,1.8,83,-1.19,94,2.46,
           108,2.17,116,3.28,127,-1.61,137,2.8,147,3.37,162,2.01,
           186,2.48,194,3.02,204,.2,212,2.06,221,-.23,233,0)+2.75*recoil
    pitch=c(0,-3,10,8,22,2,41,2.3,56,9,63,4.9,81,-.8,96,10,
            111,5,125,-3.77,138,11,147,7.4,156,-6,171,-7.6,185,.93,
            195,5,208,7,222,-2.12,233,-3)
    s,b=tap._stance(cards.home,-.059*lean,drop,lean,.47*prep,.67*lean,1.13*drop+.6*recoil,pitch)
    s.update(look=c(0,0,8,.92,26,.58,43,.84,56,.96,70,.61,93,.94,108,.85,
                    127,1,139,1,146,.94,151,-.45,170,-.37,184,.51,201,.87,225,.12,233,0),
             alert=c(0,0,9,-9.77,19,-8.3,25,-.38,73,-.47,126,-.19,148,0,
                     198,-.4,207,-10.2,218,-8,226,0),
             blink=max(_pulse(i,at,3,5) for at in (12,68,107,141,201,222)),
             brow=c(0,0,13,.5,31,-.47,44,-.96,70,-.35,82,-.85,115,-.54,129,-1.06,
                    143,-.82,152,1.03,169,.79,183,.37,200,-.38,220,.47,233,0),
             mouth=c(47,0,55,.42,64,0,86,0,94,.71,104,0,122,0,133,.88,139,1,149,0),
             helmet=.93*recoil-.57*_shock(i,6),turn=.036*lean,sway=-.05*lean)
    ex=c(0,0,18,-5,41,-8,54,11,58,13,69,7,83,-8,95,14,107,7,
         126,-10,138,15,154,14,193,14,205,-5,217,-1,233,0)
    ey=c(0,0,15,2,42,-4,49,-9,56,3.5,70,-1,82,-6,88,-9,96,4.4,
         110,2,125,-9,130,-12,139,8,150,6.3,194,6.1,205,1,215,-1.2,233,0)
    tap._arm(s,b,'near',ex,ey,x+25.4,y-75.66,0)
    # Slide the upper hand into place before the first wind-up.
    fx=mix(27.4,x+15.34*cos(a),grasp)
    fy=mix(76.16,y+15.34*sin(a),grasp)
    tap._arm(s,b,'far',.38*(fx-27.4)+.33*lean,
             .29*(fy-76.16)+.81*drop,fx-27.4,fy-76.16,0)
    s.update(grasp=grasp,angle=a,tool=g,wrench=ease((i-211)/8)*(1-ease((i-224)/9)))
    return s,b


def _aliu(i):
    def c(*v):return curve(i,*v)
    shock=_shock(i,3)
    cover=c(10,0,20,.43,27,1,191,1,203,.36,211,0)
    flinch=c(12,0,32,.73,56,.81,71,.39,95,.86,107,.51,131,.93,141,1,
             156,.82,181,.53,202,.22,213,0)
    close=c(21,0,32,.54,47,.78,51,1,60,1,70,.43,79,.47,90,1,101,1,
            110,.72,121,.81,130,1,169,1,188,.84,194,1,202,.03,213,0)
    peek=c(0,0,99,0,109,.45,119,.62,128,0,146,0,156,.84,173,.75,184,.92,193,0)
    lean=6.2*flinch+1.62*shock
    dip=c(0,0,13,1.56,24,-.11,38,1.21,47,1.52,68,.67,99,1.62,111,.88,129,2.87,
          142,2.62,152,2.18,171,1.13,196,1.5,208,2.41,222,.42,233,0)+2.48*shock
    pitch=c(0,-3,12,-1,24,-6.7,40,3.77,58,8,76,-3.4,96,9.71,115,.15,
            141,12.3,159,-4.72,169,-6.1,184,.76,195,4,210,5.67,233,-3)
    s,b=tap._stance(cards.home,4.4*flinch,dip,lean,2.43*cover,
                    8.32*flinch+2.14*shock,1.1*dip+1.17*flinch,pitch)
    s.update(blink=max(close,_pulse(i,11,3,5),_pulse(i,217,4,6)),peek=peek,
             alert=c(0,0,5,-11.86,32,-11.73,140,-11.9,151,-.4,188,-.61,202,-9.45,219,-7.21,233,0),
             look=c(0,0,9,.85,29,.28,56,.84,99,.95,115,.68,149,.22,160,-.5,
                    175,-.33,190,.53,211,.96,233,0),
             brow=-.8*flinch+.48*peek,helmet=.81*shock-.37*_shock(i,7),brace=cover)
    hx,hy=b['head'][0]
    angle=radians(pitch)
    table=c(197,0,208,1,219,.89,231,0)
    for k,d in (('near',-1),('far',1)):
        x,y=b[k+'Hand'][0]
        u,v=(-20.91,9.23) if d<0 else (29.18,5.56)
        dx=(hx+u*cos(angle)-v*sin(angle)-x)*cover
        dy=(hy+u*sin(angle)+v*cos(angle)-y)*cover
        reach=(18*d if d>0 else -5-13*ease((i-204)/11))
        dx+=table*(40+reach-x)
        dy+=(71.42-y)*table-6.41*sin(pi*cover)
        tap._arm(s,b,k,(6.01 if d<0 else 3.65)*cover+d*3.4*table+3.4*flinch,
                 -4.11*cover+.72*dip,dx,dy,0)
    s['paper']=table
    return s,b


def _foreman(i):
    def c(*v):return curve(i,*v)
    folded=c(3,0,17,.91,25,1,138,1,148,.58,155,0)
    hand=c(146,0,154,.42,161,1,170,.92,180,1,195,.96,204,.73,218,0)
    shock=_shock(i,4)
    lean=c(0,0,13,-2,23,1.93,47,2.6,61,-1.37,87,3.4,99,-2.08,119,3.66,
           138,3.6,144,-4.96,155,-6,168,-.87,182,2.32,195,1,206,2.67,216,-.79,233,0)
    dip=c(0,0,12,1.72,25,-.12,48,.36,66,.64,86,-.2,107,.41,126,-.47,
          137,.17,141,2.17,145,-1.37,152,.34,163,.66,177,.23,183,3.19,
          190,.46,201,1.36,215,.43,233,0)+shock
    pitch=c(0,-3,14,5.8,26,1.44,46,2.57,57,4.47,76,1.47,96,5,111,1.41,
            136,1,141,5,149,-9.22,162,-12,175,-8,183,7.26,190,-2.68,199,3,221,1.3,233,-3)
    s,b=tap._stance(cards.home,-.17*lean,dip,lean,1.94*hand,.62*lean,1.28*dip,pitch)
    s.update(blink=max(_pulse(i,at,3,5) for at in (16,58,97,141,182,210)),
             alert=c(0,0,27,-.4,115,-.49,139,-.26,149,-6.68,167,-6.63,181,-5.68,196,-8.81,212,-.47,233,0),
             look=c(0,0,10,.86,42,.77,59,1,76,.72,97,.97,124,.78,140,.94,
                    147,-.9,171,-.94,180,-.51,190,-.32,206,.16,219,.87,233,0),
             brow=c(0,0,11,-.47,42,-.74,71,-.15,102,-.61,133,-.83,142,-.63,149,1.53,
                    175,1.92,184,.85,193,1.24,206,-.76,221,-.54,233,0),
             mouth=c(139,0,148,.77,157,1,176,.94,187,.13,201,.46,215,0),
             helmet=.6*shock-.53*_shock(i,8),folded=folded,brace=hand,
             hair=ease((i-142)/3)*(1-ease((i-179)/3)))
    hx,hy=b['head'][0]
    angle=radians(pitch)
    inspect=c(156,0,164,1,170,.7,177,0,188,.04,196,.18,203,0)
    for k,d in (('near',-1),('far',1)):
        x,y=b[k+'Hand'][0]
        u,v=(-22+6.78*inspect,3.5-12.44*inspect) if d<0 else (24.29,-5.58-3.72*inspect)
        dx=(40-d*13.61-x)*folded+(hx+u*cos(angle)-v*sin(angle)-x)*hand
        dy=(57.44+1.7*d-y)*folded+(hy+u*sin(angle)+v*cos(angle)-y)*hand
        dx+=d*(8.4*sin(pi*hand)-2.41*sin(pi*folded))
        dy+=2.18*sin(pi*folded)
        tap._arm(s,b,k,d*(6.71*hand-2.73*folded),-10.23*hand+7.81*folded+.65*dip,dx,dy,0)
    return s,b


def _face(who,s,b):
    # Keep the enamel off this pass. Each cap has its own transform and hit area.
    head=b['head'][0]
    bare=dict(s,helmet=260)
    if who=='aliu' and s['peek']>0:
        # Split the two acting eyelids in head coordinates, through the nose.
        p.move(*head,s['pitch'])
        for left,right,blink in [(-45,9,s['blink']-s['peek']),(9,45,s['blink'])]:
            p.ctx.save()
            p.ctx.clipRect(p.sk.Rect.MakeLTRB(left,-29,right,31))
            p.face((0,0),dict(bare,pitch=0,blink=max(0,blink)))
            p.ctx.restore()
        p.end()
    else:
        p.face(head,bare)
    if who=='laojiao' and s['hair']>0:
        # Springy hair is normally hidden under the visor.
        p.move(*head,s['pitch'])
        p.ctx.saveLayerAlpha(None,round(255*s['hair']))
        p.poly('252038',-23,1,(-24,-9),(-28,-11),(-21,-12),(-24,-16),(-15,-15),
               (-17,-21),(-4,-17),(4,-22),(4,-18),(16,-20),(13,-16),
               (23,-15),(20,-11),(25,-10),(23,-5),(16,-9),(5,-11),(-4,-7),
               (-6,-10),(-15,-5),(-17,2),sw=1.58)
        p.poly('493c59',-18,-11,(-11,-11),(-12,-15),(-3,-13),(3,-18),
               (1,-14),(12,-17),(8,-12),(-2,-13),(-8,-12))
        p.ctx.restore()
        p.end()
    if who=='aliu' and s['brace']>0:
        p.move(*head,s['pitch'])
        p.ctx.saveLayerAlpha(None,round(255*s['brace']))
        p.move(12,14)
        p.oval('ffbf7d',0,.4,11.96,5.8)
        p.path('fff7d9',[-9,1,(-6,-5,6,-5,9,1),(8,3),(-5,2,-7,4,-9,1)],1.51)
        p.line('98423e',.94,-7,.23,(0,-1.5,7,.24))
        for x in [-4,1,5]:
            p.line('ac624b',.79,x,-1.8,(x-.33,2))
        p.end()
        for x,y,w,closure in [(18.55,.04,.8,s['blink']),(.25,1.36,1,s['blink']-s['peek'])]:
            f=ease((closure-.72)/.27)
            if f>0:
                p.move(x,y,0,w,f)
                d=1 if w>.9 else -1
                p.line(INK,1.55,-6.3*d,-2,(5.47*d,.32),(-6.17*d,2.37))
                p.end()
        p.ctx.restore()
        p.end()


def _base(who,s,b):
    p.move(-40,0)
    p.arm(b,s,'far')
    p.leg(b,s,'far')
    p.leg(b,s,'near')
    p.body(b,s)
    p.arm(b,s,'near')
    _face(who,s,b)
    p.end()


def _cap_position(who,i,s,b):
    hx,hy=b['head'][0]
    x,y,angle=hx-40,hy,s['pitch']
    if who=='laojiao' and 143<=i<=191:
        if i<=181:
            # Free flight between two independently animated head positions.
            t=(i-143)/38
            _,a=_foreman(143)
            _,z=_foreman(181)
            x=mix(a['head'][0][0],z['head'][0][0],t)-40+5.63*sin(pi*t)
            y=mix(a['head'][0][1],z['head'][0][1],t)-4*46.27*t*(1-t)
            angle=curve(i,143,_foreman(143)[0]['pitch'],155,17,164,5.42,174,-6.42,181,_foreman(181)[0]['pitch'])
        else:
            u=(i-181)/10
            y-=4*3.56*u*(1-u)
            angle+=5.13*sin(pi*u)
    return x,y,angle


def _cap(s,at):
    p.move(*at)
    p.helmet(s)
    p.end()


def _forearm(b,k):
    e=b[k+'Arm'][0]
    w=b[k+'Hand'][0]
    far=k=='far'
    for color,width in [(INK,14.8),('c06a3e',11.9),('e28b4d' if far else 'ffb36b',10.5)]:
        p.line(color,width,*e,w)
    p.line('fba663' if far else 'ffce8a',1.96,e[0]+.24,e[1]-3,
           (w[0]-.3,w[1]-2.59))


def _palm(k,s,b,glove=False):
    # Fingers actually land on the ear or the edge of the helmet.
    x,y=b[k+'Hand'][0]
    d=1 if k=='near' else -1
    p.move(x,y,s['pitch']+d*(23 if glove else 13),d,1)
    color,shade,hi=('fff1cb','dda77a','fffadd') if glove else ('ffb96d','d17742','ffcf95')
    p.oval(shade,-.71,.64,8.2,9.17,1.57)
    p.oval(color,-.38,.36,7.83,8.32)
    for j in (1,0,-1):
        p.move(j*4.1,-.32,6*j)
        height=11.7-1.92*abs(j)
        p.box(shade,-2.59,-height,5.18,height+2,2.41,1.24)
        p.box(color,-2.08,-height+.1,4.02,height+2,2.06)
        p.line(hi,1.13,-.61,-height+2.1,(-.61,-height+4.48))
        p.end()
    p.oval(color,-.52,2.49,6.24,4.77)
    p.path(color,[3,.37,(7.54,-8.72,12.13,-5.7,8.22,1.02),(7.34,4.94,5.72,6,4.4,6)],1.17)
    p.line(shade,.96,3.23,.56,(.53,1.26,-.17,3.2))
    p.end()


def _cover(who,s,b):
    f=s['brace']
    fold=s.get('folded',0)
    paper=s.get('paper',0)
    if max(f,fold,paper)<=0:return
    p.move(-40,0)
    for k in ('far','near'):
        p.ctx.saveLayerAlpha(None,round(255*ease(max(f,fold,paper)*2.55)))
        _forearm(b,k)
        if (f<.53 and fold>.29) or paper>.31:
            x,y=b[k+'Hand'][0]
            cards._hand(who,k,x,y,0)
        if f>0:
            p.ctx.saveLayerAlpha(None,round(255*ease(f/.53)))
            _palm(k,s,b,who=='laojiao')
            p.ctx.restore()
        p.ctx.restore()
    p.end()


def _hammer(s,b):
    a=s['angle']
    g=s['tool']
    x,y=b['nearHand'][0]
    p.move(x-40,y,a*180/pi,g,g)
    p.box('804128',-11,-3.36,54,6.72,2.31,1.81)
    p.box('d68638',-10,-2.81,50.57,3.75,1.2)
    p.line('f7bd62',1.04,-9,-1.72,(36,-1.72))
    p.box('5e3a38',-10.06,-3.33,4.23,6.62,1,1.13)
    p.box('624649',29.84,-4.6,7.33,9.34,1.52,1.37)
    p.box('b58c75',31.26,-3.82,2.37,6.58,.47)
    p.move(SHAFT,0,12)
    p.path('4a455f',[-8,-8,(-4,-13),(6,-13),(9,-10),(9,8),(6,11),(-6,11),(-8,8)],2)
    p.poly('696983',-6,-7,(-3,-10),(7,-10),(7,6),(4,8),(-6,8))
    p.poly('aaaabd',-6,-7,(-2,-11),(5,-11),(1,-7),(1,8),(-6,8))
    p.poly('dedee0',-5,-7,(-2,-11),(5,-11),(2,-8))
    p.line('fff5dc',1.13,-4,-7,(-4,3))
    p.line('414259',1.19,1,-7,(6,-10))
    p.oval('838596',.3,8.92,6.17,1.28)
    p.end()
    p.end()


def _grip(s,b,k):
    x,y=b[k+'Hand'][0]
    dark=k=='far'
    p.move(x-40,y,180*s['angle']/pi,1,-1 if dark else 1)
    color,shade,lit=('ee9754','bc643a','ffd181') if dark else ('ffba73','d7753f','ffdb9e')
    p.path(color,[-7,-2,(-8,-8,1,-11,5,-6),(8,-4),(8,2),(5,7,0,9,-7,6)],1.73)
    for j in (-1,0,1):
        p.move(j*4.13,.52,-6*j)
        p.box(shade,-2.64,-2.45,5.37,9.09-abs(j),2.51,1.42)
        p.box(color,-2.03,-2.81,4.15,8.27-abs(j),1.95)
        p.line(lit,1.19,-.47,-1.13,(-.47,1.72))
        p.end()
    p.path(color,[-4,-5,(-1.16,-9,7,-7.54,7.14,-3),(7.64,-.32,4.38,1.35,2.45,-.62),
            (1,-2,-.55,-2.2,-1.81,-2.7)],1.1,'944228')
    p.line(lit,1.14,.43,-5.83,(3.74,-5.13))
    p.end()


def _grips(s,b):
    if s['tool']>0:
        p.ctx.saveLayerAlpha(None,round(255*ease(s['grasp']*1.65)))
        for k in ('far','near'):_grip(s,b,k)
        p.ctx.restore()
    if s['wrench']>0:
        x,y=b['nearHand'][0]
        p.ctx.saveLayerAlpha(None,round(255*ease(s['wrench']*2)))
        cards._hand('dali','near',x-40,y,0)
        p.ctx.restore()


def _front_arms(s,b):
    p.ctx.saveLayerAlpha(None,round(255*ease(s['grasp']*2.31)))
    p.move(-40,0)
    for k in ('far','near'):_forearm(b,k)
    p.end()
    p.ctx.restore()


def _legs():
    for side in (-1,1):
        p.move(31*side,0,0,side,1)
        for start,end in [((9,78),(-7,96)),((-9,78),(7,96))]:
            sx,sy=start
            ex,ey=end
            p.line(INK,9.5,sx,sy,end)
            p.line('985334',6.11,sx,sy,end)
            p.line('e78b36',4.1,sx,sy-1,(ex,ey-1))
            p.line('ffc76f',1.1,sx,sy-1.4,(ex+.71,ey-2.1))
            p.box('5d3640',ex-4.7,95,9.42,3.4,1.1,1.16)
        p.end()


def _bench():
    p.path('ab5130',[-56,76,(-51,70),(51,70),(56,76),(56,84),(-56,84)],1.87)
    p.poly('ffca65',-55,76,(-50,70.5),(51,70.5),(55,76))
    p.box('ef983c',-55,76.4,110,5.04,.33)
    p.line('ffed99',1.4,-53,76,(53,76))
    for x in (-50,-14,21,49):
        p.box('794033',x-1.2,78.31,2.4,2.55,.61)
        p.box('ffe092',x-1.22,78.27,1.73,.98)
    for x in [-38,-7,32]: p.line('c26c32',.96,x,80,(x+6.27,80))
    for x in (-31,31):
        p.oval('c76926',x,80,3.25,3.21,1.1)
        p.oval('ffce77',x-.47,79.61,1.43)


def _pin(i):
    base=NAIL_X-cards.centres['props']
    y=_nail(i)
    h=WOOD_Y-y
    p.oval('753623',base,WOOD_Y-.58,4.97,1.02)
    if h>2:
        p.box('6e6472',base-1.85,y+1.32,3.7,h-1.32,.63,1.36)
        p.box('f8eed3',base-.78,y+1.41,1.47,h-1.53,.23)
    p.oval('4d465b',base,y+1.57,6.13,2.17,.96)
    p.oval('b7b5b8',base,y+.93,5.7,1.73)
    p.oval('fff5d9',base-.46,y+.5,4.03,.69)


def _flash(i):
    # Tiny chips travel away from the contact and fall back onto the wood.
    for t,amount in zip(HITS,(.68,.81,1)):
        if not 0<=i-t<11:continue
        u=(i-t)/11
        k=amount*(1-u)
        for d in [-1,1]:
            p.move(NAIL_X-153+d*(8+11*u),_nail(i)-1-9.2*sin(u*pi),0,d*k,k)
            p.poly('ffd039',-2,-1,(3,-3),(6,-9),(6,-3),(12,-5),(7,.67),
                   (10,3.7),(3,2),sw=1.21)
            p.line('fffac8',1.36,2,-1,(5,-1.77))
            p.end()


def _board(add,i):
    alpha=ease(i/13)*(1-ease((i-219)/14))
    if alpha<=0:return
    def faded(draw,amount=alpha):
        def wrapped():
            p.ctx.saveLayerAlpha(None,round(255*amount))
            draw()
            p.ctx.restore()
        return wrapped
    def shade():
        for d in (-1,1):p.oval('46201831',d*31,98.5,15,1.74)
    add('prop_tableShadow',1,faded(shade))
    add('prop_trestles',5,faded(_legs))
    add('prop_plank',6,faded(_bench))
    nail=ease((i-7)/9)*(1-ease((i-211)/10))
    if nail>0:add('prop_nail',7,faded(lambda:_pin(i),nail))
    if any(0<=i-t<11 for t in HITS):add('prop_impact',15,lambda:_flash(i))
    roll=ease((i-199)/15)
    if roll>0:
        def plans():
            p.move(4,73.83,0,.70,.53)
            p.ctx.clipRect(p.sk.Rect.MakeLTRB(54-110*roll,-10,56,10))
            cards._blueprint()
            p.end()
        add('prop_plan',8,faded(plans))


def layers(who,clip,i):
    assert clip=='hammer' and 0<=i<LENGTH
    if i in (0,LENGTH-1):
        # Reuse the shared neutral pose on both cuts, including its exact edge pixels.
        return {('prop_'+who+'Shadow' if key.startswith('prop_shadow_') else key):part
                for key,part in cards.layers(who,'open',0).items()}
    parts={}
    def add(name,z,draw,top=0):
        def place():
            p.move(0,-top,0,-1 if who=='laojiao' else 1,1)
            draw()
            p.end()
        im=p.render(144,-72,place)
        rect=im.getbbox()
        if not rect:return
        l,t,r,b=rect
        assert l>0 and r<288 and t>0 and b<204,(who,name,i,rect)
        left=cards.centres[who]-72+l/2
        y=top+t/2
        assert left>=-110 and left+(r-l)/2<=306 and y>=-90 and y+(b-t)/2<=101,(name,i,left,y)
        parts[name]=im.crop(rect),left,y,z
    if who=='props':
        _board(add,i)
        return parts
    s,b={'dali':_dali,'aliu':_aliu,'laojiao':_foreman}[who](i)
    add('prop_'+who+'Shadow',1,cards._shadow)
    add(who,3 if who=='aliu' else 4,lambda:_base(who,s,b))
    at=_cap_position(who,i,s,b)
    add('prop_'+who+'Helmet',9,lambda:_cap(s,at),min(0,floor(at[1])-39))
    if who=='dali':
        if s['tool']>0:
            y=b['nearHand'][0][1]+s['tool']*SHAFT*sin(s['angle'])
            add('dali_forearms',11,lambda:_front_arms(s,b))
            add('prop_hammer',12,lambda:_hammer(s,b),min(0,floor(y)-27))
        if s['wrench']>0:
            x,y=b['nearHand'][0]
            add('prop_wrench',12,lambda:cards._wrench(x-40,y,-39,s['wrench']))
        add('dali_fingers',14,lambda:_grips(s,b))
    else:
        add(who+'_hands',10,lambda:_cover(who,s,b))
    return parts
