"""Pocket smithy. Authored in stage points at 60 Hz, right-facing.
Hand, die and workpiece share their contact planes on both branches.
"""
from math import sin, cos, radians, pi, floor
import cards
import ink as p
import tap
from performance import curve, ease, mix

LENGTH = 224
BRANCH = 92
PEAK = 130
HIT = 105
CATCH = 151
DIE = 83
BED = 74
SHAFT = 33


def _beat(i,at,up,down):
    return curve(i,at-up,0,at,1,at+down,0)


def _actor(i,boost):
    def c(*v):return curve(i,*v)
    def pulse(t,u,d):return _beat(i,t,u,d)
    power=boost*ease((i-BRANCH)/9)
    load=pulse(108,6,12)
    recoil=pulse(119,9,20)
    tuck=pulse(198,15,13)
    lean=c(0,0,9,-5,21,10,27,5,35,9,47,4,57,6,69,-4,81,-14,94,-17,
           100,-9,106,14,110,16,121,-6,138,-4,154,8,166,1,180,4,
           192,-4,199,1,211,3,223,0) - power*(2.4*pulse(97,5,6)+5*recoil)
    drop=c(0,0,9,3.9,18,1,23,4,30,.2,46,1.2,56,3.54,68,-.9,80,-1.68,94,.31,
           99,-1.82,104,1.44,108,6.85,117,-.88,126,.71,143,.1,154,3.92,
           164,-.71,177,1.31,184,.74,198,4.16,210,-.72,223,0) + power*(load-recoil)
    pitch=c(0,-3,10,10,19,5,25,9,37,2,51,10,63,6,77,-1,94,3,101,-.22,
            109,12,115,5,126,-11,137,-8,151,4,156,6,166,-3,180,4,188,2,
            199,10,210,-5,223,-3)-power*(4*recoil+6*pulse(166,14,16))
    s,b=tap._stance(cards.home,-.065*lean,drop,lean,2.2*pulse(93,24,12),
                    .63*lean-1.8*recoil,1.04*drop+1.1*load,pitch)
    s.update(sway=-.049*lean,turn=.032*lean,helmet=.84*pulse(25,3,6)-.65*pulse(98,5,7)
             +1.93*pulse(110,4,6)-1.42*pulse(118,5,9)+.69*pulse(156,4,6),
             alert=c(0,0,8,-8.14,15,-.5,40,-.4,54,-.48,64,-8,72,-.52,105,0,
                     123,-1,153,0,180,-.9,197,-7,211,-.51,223,0),
             look=c(0,0,7,1,19,.63,33,.38,47,.9,65,.76,77,.93,109,.92,
                    115,-.47,129,-.66,143,.31,153,.74,163,.06,180,.59,198,.87,209,.01,223,0)
                  -power*(.24*recoil+.69*pulse(164,12,13)),
             brow=c(0,0,9,-.47,21,-.75,35,.85,49,.56,61,-.78,86,-.92,101,-1.16,
                    109,-.9,118,1.38,131,1,151,.44,158,.79,182,.38,200,-.13,210,.44,223,0),
             blink=max(pulse(t,3,5) for t in (10,25,61,108,155,201,214)),
             mouth=c(75,0,90,.59,99,.76,106,1,113,0),
             smile=c(25,0,35,.44,54,0,119,0,131,.78,153,.53,169,1,196,.8,210,.55,223,0))
    # Thumb leads the wrist out of the pouch. At impact the steel face
    # follows the top edge of the collapsing nut for three full exposures.
    hx=c(0,14.6,10,24,22,17,42,15,57,24,67,12,74,8,84,15,94,13,99,22,103,40,
         HIT,DIE-SHAFT,108,DIE-SHAFT,113,36,123,16,138,10,152,14,162,23,174,25,
         184,18,200,21,212,13,223,14.6)
    hy=c(0,75.66,10,68,21,75,36,78,47,74,57,71,65,61,74,50,83,31,93,34,99,26,
         103,37,HIT,47,108,59.4,113,53,123,68,136,71,146,70,156,63,171,73,182,74,
         198,69,211,73,223,75.66)
    if HIT<=i<=108:hy=47+12.4*ease((i-HIT)/3)
    a=c(51,-131,65,-103,73,-117,82,-97,94,-123,98,-117,101,-74,104,-17,
        HIT,0,108,0,115,-9,124,-30,135,-113,146,-108,162,-85,174,-37)
    ex=c(0,0,12,4,27,-1,49,1,56,4,68,-5,79,-13,93,-14,100,-5,106,21,
         111,18,120,6,130,-3,148,-2,166,2,179,3,199,1,215,-1,223,0)
    ey=c(0,0,12,1,26,3,43,4,57,2,72,-4,83,-16,94,-13,100,-24,105,-9,
         109,4,120,2,132,5,154,1,168,3,181,1,199,4,223,0)
    tap._arm(s,b,'near',ex,ey,hx-14.6,hy-75.66,0)
    # Other hand sets down the folding anvil, rolls out the hex blank,
    # retreats clear of the swing and cups the star on both landings.
    x=c(0,67.4,9,59,17,77,23,81,27,79,34,72,40,77,46,78,56,64,70,60,
        90,50,100,54,108,61,122,70,139,77,151,80,158,81,169,77,179,79,
        187,73,199,43,204,46,213,65,223,67.4)
    y=c(0,76.16,10,69,16,64,22,78,26,73,34,57,39,50,46,52,56,60,69,66,
        94,67,101,70,109,75,120,68,132,61,145,57,151,58,155,65,161,54,171,57,
        178,59,182,62,189,53,199,68,205,68,216,78,223,76.16)
    tap._arm(s,b,'far',.46*(x-67.4)+.12*lean+3.6*tuck,.43*(y-76.16)+.53*drop,
             x-67.4,y-76.16,0)
    # Keep both pupils clear of the curved lid at the high point.
    s['alert']-=2.7*max(0,-s['look'])
    s['look']=max(-.27,s['look'])
    s.update(angle=a,tool=c(55,0,70,1,157,1,174,0))
    return s,b


def _shadow(b):
    p.oval('36201831',b['spine'][0][0]+1,97,30,3.10)
    for k in ('far','near'):
        p.oval('58201831',b[k+'Boot'][0][0]+1,98-(k=='far'),13,1.57)


def _body(s,b):
    p.arm(b,s,'far')
    p.leg(b,s,'far')
    p.leg(b,s,'near')
    p.body(b,s)
    p.arm(b,s,'near')
    p.face(b['head'][0],s)


def _palm(s,b,i):
    # Fingers come forward only after the hammer clears the work.
    x,y=b['farHand'][0]
    e=b['farArm'][0]
    openhand=curve(i,118,0,135,1,208,1,216,0)
    if not openhand:return
    p.ctx.saveLayerAlpha(None,round(255*ease(openhand*2)))
    for color,width in ((p.INK,14.9),('c06639',12),('ef9455',10.5)):
        p.line(color,width,*e,(x,y))
    p.move(x,y,-7+15*_beat(i,154,5,7))
    p.path('d97543',[-9,-4,(-5,-12,1,-7,2,-5),(8,-7,13,-8,12,-3),
                     (11,3,5,7,-4,6),(-7,5,-9,2,-9,-4)],1.7)
    p.path('ffb568',[-8,-4,(-6,-10,-2,-7,1,-5),(7,-6,10,-8,11,-5),
                     (11,-1,4,5,-4,4),(-7,4,-8,.5,-8,-4)])
    p.line('ffd999',1.7,-5,-5,(-2,-3,3,-3,8,-5))
    for j in [3,7]:p.line('b35839',1.07,j,2,(j-.28,.11,j-1.4,-1))
    p.end()
    p.ctx.restore()


def _anvil(i):
    # One compact telescoping die, unfolded from the belt and latched
    # against the floor. Its top plane never leaves the blank.
    def c(*v):return curve(i,*v)
    k=c(10,0,19,.59,24,1,188,1,193,.62,201,0)
    x=c(10,63,19,80,23,DIE,193,DIE,201,51)
    y=c(10,74,15,64,22,98,193,98,201,71)
    v=c(17,.81,21,.93,24,1.04,27,.93,30,1,187,1,193,.31)
    p.move(x,y,0,k,k*v)
    p.path('38354e',[-13,-1,(-11,-6),(-6,-7),(-5,-12,-14,-15,-15,-19),
                     (13,-18),(4,-13,7,-6),(12,-6),(15,-1)],1.9)
    p.poly('646b8d',-9,-6,(-5,-8),(-7,-14),(7,-14),(4,-12),(6,-7),(9,-6))
    p.poly('9abcd6',-8,-7,(-6,-8),(-7,-13),(-3,-13),(-2,-8))
    p.box('545875',-13,-5,27,5,.9,1.45)
    p.box('909dbd',-12,-4.6,24,1.56,.41)
    p.box('becede',-10,-4.3,5,.94)
    p.path('414462',[-16,-22,(-14,-24),(13,-24),(17,-20),(22,-19),
                     (18,-14,10,-14),(8,-12),(-11,-12),(-16,-15)],1.82)
    p.poly('7b85a9',-14,-21,(15,-21),(21,-18),(16,-16,8,-16),(7,-14),(-12,-14))
    p.poly('a6bed8',-14,-21,(-1,-21),(-6,-14),(-12,-14))
    p.poly('deebee',-15,-21,(-13,-23),(12,-23),(15,-21))
    p.line('fff9de',1.31,-14,-20,(-2,-20))
    p.box('b05a30',-4.1,-17.91,9,8,1.71,1.19)
    p.box('ffa937',-3,-17,6.6,5.3,.9)
    p.poly('fff39f',0,-17,(2.6,-14.6),(.1,-12.4),(-2,-14.3))
    p.end()


def _hammer(s,b):
    x,y=b['nearHand'][0]
    k=s['tool']
    p.move(x,y,s['angle'],k,k)
    p.box('7d3828',-10,-2.69,43,5.38,1.38,1.64)
    p.box('de8333',-9,-2.03,40,2.69,.92)
    p.line('ffd276',1.12,-7,-1.12,(25,-1.12))
    for u in [-10,15,20]:
        p.box('7c3528',u,-3.18,4,6.36,.93,1.4)
        p.box('ffae37',u+.33,-2.59,2.93,3.76,.72)
    p.move(SHAFT,0)
    p.path('363550',[-9,-9,(-6,-12),(6,-12),(9,-9),(7,-5),(7,5),(9,7),
                     (9,10),(-9,10),(-9,7),(-7,5),(-7,-5)],1.92)
    p.poly('7686ab',-8,-8,(-6,-11),(6,-11),(8,-8),(5,-5),(5,5),(-6,5),(-6,-5))
    p.poly('b4cde2',-7,-9,(-5,-11),(-1,-11),(-3,-6),(-3,4),(-6,4),(-6,-6))
    p.line('fffce7',1.26,-6,-9,(-2,-9))
    p.box('9dafc9',-8,6.81,16,2.39,.35)
    p.box('f5f3db',-7,7.09,6.55,1.26,.23)
    p.oval('b26332',0,-.44,5,5,1.2)
    p.oval('ffa83a',-.31,-1,4.19)
    p.poly('ffffa8',0,-4,(1,-2),(3,-1),(1,0),(0,2),(-1,0),(-3,-1),(-1,-2))
    p.end()
    p.end()


def _fingers(s,b):
    # Knuckles rotate around the wooden shaft, thumb wraps the top.
    x,y=b['nearHand'][0]
    p.ctx.saveLayerAlpha(None,round(255*ease(s['tool']*2)))
    e=b['nearArm'][0]
    for color,w in ((p.INK,14.8),('d27643',11.94),('ffb769',10.73)):
        p.line(color,w,*e,(x,y))
    p.move(x,y,s['angle'])
    p.oval('d16c3d',0,0,8,8,1.48)
    for j in (-1,0,1):
        p.move(j*4.46,.5,6*j)
        p.box('c3643c',-2.8,-3.12,5.6,9.28-abs(j),2.47,1.19)
        p.box('ffb66a',-2.18,-3.55,4.36,8.36-abs(j),2.13)
        p.line('ffda97',1.42,-.7,-1.89,(-.7,.61))
        p.end()
    p.path('ffb66a',[-6,-3,(-4,-9,6,-9,7,-4),(8,-.1,4,1,2,-1),(0,-3,-3,-2,-4,-2)],1.26)
    p.line('ffdb93',1.24,-1,-5.49,(3,-5))
    p.end()
    p.ctx.restore()


def _blank(i,b):
    x,y=b['farHand'][0]
    if i<=42:
        x+=6
        y-=6.3
    else:
        u=min(1,(i-42)/10)
        x=mix(83.73,DIE,u)
        y=mix(44.28,66,u)-4*6.6*u*(1-u)-1.95*_beat(i,55,3,3)
    r=curve(i,27,-50,42,-28,52,4,57,-2,60,0)
    k=curve(i,27,0,37,1)
    squeeze=ease((i-HIT)/3)
    p.move(x,y+6.2*squeeze,r,k*(1+.34*squeeze),k*(1-.775*squeeze))
    shape=[-9,0,(-4.5,-7.5),(4.5,-7.5),(9,0),(4.5,7.5),(-4.5,7.5)]
    p.path('4a4760',shape,1.77)
    p.poly('8da1b7',-8,0,(-4,-7),(4,-7),(6,1),(2.8,5.5),(-4.23,5.5))
    p.poly('eaf0de',-8,0,(-4,-7),(4,-7),(2,-4),(-3,-4),(-6,0))
    p.poly('becee0',-7,1,(-3,-1),(-2,5),(-4,5))
    p.oval('272239',0,0,4.49,4.44,.94)
    p.oval('58596a',.17,1.39,3.53,2.38)
    p.line('bac2d5',1.14,3.9,5,(6,1))
    p.end()


def _flight(i,boost,b):
    x,y=b['farHand'][0]
    end=y-15
    if i<=CATCH:
        t=(i-109)/(CATCH-109)
        x=mix(DIE,80,t)+6*sin(pi*t)
        y=mix(70,43,t)-4*(48+32*boost)*t*(1-t)
    elif i<=157:
        y=end
    elif i<=179:
        t=(i-157)/22
        x+=sin(pi*t)*(6 if boost else 3)
        y=end-4*(11+29*boost)*t*(1-t)
    else:
        y=end+14*ease((i-188)/11)
    turn=curve(i,109,(-328 if boost else -61),117,-23,128,8,139,-6,152,8,
               158,-7,165,21 if boost else 7,171,-15 if boost else -7,181,5,190,-9,200,26)
    k=curve(i,109,.39,117,1.08,123,1,181,1,190,.83,201,0)*(1+.11*boost)
    squash=curve(i,109,.64,114,-.14,121,0,148,-.08,152,.24,157,.03,
                 160,-.13,169,0,177,-.04,180,.16,186,0)
    return x,y,turn,k*(1+.53*squash),k*(1-squash)


def _star(i,boost,at):
    p.move(*at)
    # Five rounded tips, a burnished bevel and a moving glint in the top point.
    shape=[-2.3,-11.6,(0,-15.3,2.12,-11.6),(5,-6.27),(12.8,-5.2),
           (16.55,-4.37,13.45,-1.33),(8.14,3.33),(9.41,10.37),
           (9.97,14.83,6.4,12.76),(0,9.19),(-6.4,12.76),
           (-9.97,14.83,-9.41,10.37),(-8.14,3.33),(-13.45,-1.33),
           (-16.55,-4.37,-12.8,-5.2),(-5,-6.27)]
    p.path('db6524',shape,1.87,'391932')
    p.move(0,-.9,0,.965,.907)
    p.path('ffbc1f',shape)
    p.end()
    p.move(-.52,-1.32,0,.84,.82)
    p.path('ffe344',shape)
    p.end()
    p.poly('fff38a',-12,-3,(-4,-5),(0,-11),(1,-5),(-5,-2))
    p.line('fffddb',1.58,-9,-3.4,(-5.27,-4.2))
    wink=max(_beat(i,132,3,4),_beat(i,153,3,4),_beat(i,182,3,4))
    for d in [-1,1]:
        p.oval('f78834',5.74*d,2.21,1.85,1.24)
        close=0 if d==1 and 125<=i<=140 else wink
        p.move(3.69*d,-.5,0,1,1-.87*close)
        p.oval('311833',0,0,1.28,2.32)
        p.box('fffceb',-.66,-1.46,.93,.95)
        p.end()
        if close>.53:p.line('311833',1.12,2*d,.23,(3.9*d,-1.54,5.36*d,.02))
    p.line('562035',1.43,-1.81,2,(0,5.34,1.78,2))
    if boost:p.box('fffed8',5.37,7.64,1.82,1.8)
    p.end()


def _glint(x,y,k):
    if k<=.04:return
    p.move(x,y,0,k,k)
    p.poly('ffbc26',-1,-5,(1,-5),(1,-2),(2,-2),(2,-1),(4,-1),(4,1),
           (2,1),(2,2),(1,2),(1,5),(-1,5),(-1,2),(-2,2),(-2,1),(-4,1),
           (-4,-1),(-2,-1),(-2,-2),(-1,-2),sw=.98,edge='79341d')
    p.box('fffede',-1,-2,2,4)
    p.end()


def _sparks(i,boost):
    # Low, dense impact; higher, widely separated pixels at the crest.
    n=i-HIT
    if 0<=n<19:
        u=n/19
        for j in range(12 if boost else 6):
            a=radians(-173+j*(151/(11 if boost else 5)))
            distance=9+(1-(1-u)**2)*(14 if j%3 else 27)
            x=DIE+cos(a)*distance*(1 if cos(a)<0 else .61)
            y=63+sin(a)*distance*(1.46 if boost else 1)+12*u*u
            _glint(x,y,(.54+.21*(j%3))*(1-u))
        if n<7:
            p.move(DIE,68,0,1,1-n/7)
            p.poly('ffb733',-19,-8,(-9,-5),(-13,-14),(-2,-7),(0,-17),(5,-6),
                   (17,-15),(12,-4),(22,-8),(14,1),(-3,4),(-10,1),sw=1.1,edge='b53722')
            p.poly('fffccc',-16,-6,(-4,-2),(-1,-9),(4,-3),(14,-6),(5,1),(-5,1))
            p.end()
    if boost:
        for j,(x,y,t) in enumerate(((65,-8,122),(52,-23,127),(79,-42,130),(101,-34,133),
                                  (103,-11,138),(64,-16,141),(76,4,158),(101,8,166),(63,-1,170))):
            _glint(x,y+(i-t)*.41,(1.31 if j%3 else .82)*_beat(i,t,6,9))
    else:
        _glint(104,17,.84*_beat(i,130,4,8))
        _glint(76,-2,.83*_beat(i,136,5,7))
    _glint(40,61,.86*_beat(i,203,4,9))


def layers(i,boost):
    assert 0<=i<LENGTH
    boost=bool(boost and i>BRANCH)
    s,b=_actor(i,boost)
    parts={}
    def add(key,z,draw,left=-12,width=128,top=0):
        def placed():
            p.move(0,-top)
            draw()
            p.end()
        tile=p.render(width,left,placed)
        rect=tile.getbbox()
        if not rect:return
        l,t,r,d=rect
        assert l>0 and r<width*2 and t>0 and d<204,(key,i,rect)
        x,y=left+l/2,top+t/2
        assert x>-24 and left+r/2<111 and y>-64 and top+d/2<101,(key,i,x,y,left+r/2,top+d/2)
        parts[key]=tile.crop(rect),x,y,z
    add('prop_daliShadow',1,lambda:_shadow(b))
    add('dali',3,lambda:_body(s,b),-20,130,min(0,floor(b['head'][0][1])-30))
    if 10<i<201:
        k=curve(i,16,0,22,1,193,1,201,0)
        if k:add('prop_anvilShadow',2,lambda:p.oval('4a201831',DIE,98,18*k,2),57,52)
        add('prop_anvil',4,lambda:_anvil(i),26,88)
    if 27<i<=108:add('prop_hex',5,lambda:_blank(i,b),42,68)
    if s['tool']>0:
        x,y=b['nearHand'][0]
        top=min(0,floor(y+SHAFT*s['tool']*sin(radians(s['angle'])))-20)
        add('prop_mallet',6,lambda:_hammer(s,b),-26,136,top)
        add('dali_grip',7,lambda:_fingers(s,b),-22,102)
    if 118<i<216:add('dali_palm',8,lambda:_palm(s,b,i),19,86)
    if 109<=i<201:
        at=_flight(i,boost,b)
        add('prop_star',9,lambda:_star(i,boost,at),16,98,min(0,floor(at[1])-25))
    if HIT<=i<187 or 199<i<212:
        add('fx_sparks',10,lambda:_sparks(i,boost),21,92,-52 if 125<=i<=150 else (-31 if 118<=i<=124 or 151<=i<184 else 0))
    return parts
