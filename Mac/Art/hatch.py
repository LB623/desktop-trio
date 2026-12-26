"""A spotted egg bounces down the line of hardhats. All poses use 60 Hz.
Coordinates are in stage points with Y down. Only the last hop is redirected.
"""
from functools import lru_cache
from math import cos, degrees, pi, radians, sin
import sys

import cards, forge, identities, night, pickup, receive, turn
import ink as p
from archive import Bank, dump, res
from performance import curve, ease, mix, sat

LENGTH = 396
CHOICE = 156
LAND = 198
CRACK = 243
TAKEOFF = 334
ROUTES = ('dali','aliu','laojiao')
TAPS = (('laojiao',37,44),('dali',98,105),('aliu',150,CHOICE))
KNOCKS = (282,313)
# The centre of the hammer's striking face lands at t=.64 along the dome's
# second cubic. The tangent there is 37.5 degrees, in helmet space.
HAMMER_POINT = (17.95,-19.27)
pulse = receive._pulse


def rotate(x,y,a):
    t = radians(a)
    return x*cos(t)-y*sin(t), x*sin(t)+y*cos(t)


def side(who):
    return -1 if who=='laojiao' else 1


def aim(i,who):
    # Track the flight with the eyes first. The shoulders follow a few
    # ticks later. Never look ahead into the player's undecided branch.
    u = cards.centres[who]
    for name,hit,leave in TAPS:
        x = cards.centres[name]
        if i<=hit:
            if name=='laojiao':
                return mix(205,x,min(1,i/hit))
            return mix(start,x,(i-release)/(hit-release))
        if i<=leave:
            return x
        start,release = x,leave
    return mix(start,u,sat((i-release)/(LAND-release))) + side(who)*99*ease((i-TAKEOFF)/36)


@lru_cache(maxsize=4096)
def actor(id,i,who):
    c = lambda *k: curve(i,*k)
    lag = {'laojiao':0, 'dali':7, 'aliu':14}[id]
    centre = cards.centres[id]
    target = i>CHOICE and id==who
    at = next(t for name,t,_ in TAPS if name==id)
    # A-Liu ducks a beat late. The second and third headers carry less
    # weight. Their knees and wrists absorb different amounts of the blow.
    hurry = {'dali':.82,'aliu':1.12,'laojiao':1}[id]
    contact = [(at,hurry)]
    if target:
        contact.append((LAND,.86))
        if who=='dali':
            contact.extend(zip(KNOCKS,(.60,1.15)))
    def beats(*keys):
        return sum(w*curve(i-t,*keys) for t,w in contact)
    start = ease((i-lag)/15)
    awake = start*(1-ease((i-372)/23))
    look_at = aim(max(0,i-1),who)
    catchup = aim(max(0,i-7),who)
    u = side(id)*(look_at-centre)-12
    glance = max(-1,min(1,u/54))
    follow = max(-1,min(1,(side(id)*(catchup-centre)-12)/84))
    weight = beats(-11,0,-4,.17,0,.08,4,1,9,-.12,15,.24,25,0)
    brace = beats(-16,0,-4,.78,0,.47,6,1,13,.71,21,.16,28,.26,42,0)
    bump = beats(-1,0,2,1,5,-.32,9,.16,16,0)
    blink = max([pulse(i,t+2,3,6) for t,_ in contact]+[
        pulse(i,v+lag,3,4) for v in (16,63,118,176,233,323,373)])
    peep = pulse(i,CRACK+5+lag*.32,6,16)
    settle = pulse(i,266,3,7) if target else 0
    wobble = pulse(i,216,2,5) if target else 0
    tease = c(171,0,195,.47,221,1,235,.64,244,.78,254,-.64,267,1,282,.71,322,.94,337,.28,353,0)
    chuckle = c(244+lag,0,265+lag,1,315,.82,329,.97,354,.31,385,0)
    bob = sin(.059*i+lag)*.49 + sin(.103*i+.9*lag)*.18
    sleep = c(263,0,280,.45,293,.86,302,.75,316,1,322,.92,328,0) if target and id=='aliu' else 0
    boss = c(273,0,288,.22,304,1,318,.87,329,.39,352,0) if target and id=='laojiao' else 0
    jolt = pulse(i,328,5,12) if target and id=='aliu' else 0
    share = 0 if target else 1
    crowd = follow*tease*share
    kick = pulse(i,TAKEOFF+3,5,10)*target
    # The rigid boots stay planted. Shift the pelvis opposite the crown,
    # allow the wrists to trail, then let the ridge settle after each nod.
    lean = (3.9*follow + 3.18*crowd + 2.7*bob - 4.6*peep + 4.2*weight
            + 7.7*sleep - 5.1*jolt - 8*boss + 3.4*kick)*awake
    dip = (.55 + .62*bob + 5.63*weight + .92*tease + 1.12*peep + 2.22*sleep + 1.52*settle + .8*wobble
           + 1.08*boss + 2.65*kick + (1+sin(.35*i+lag))*.79*chuckle*share)*awake
    pitch = -3 + (-8.7 + 4.25*abs(follow) + 1.7*bob + 12.5*weight
                  + 27*sleep - 4.1*jolt - 4*boss - 5.4*peep + 4.5*kick
                  + share*chuckle*3.9*(1+sin(.34*i+lag)))*awake
    # The middle worker has to look over both shoulders. His pupils lead
    # the turn. Finish it well before the egg touches his helmet.
    yaw = 1
    if id=='aliu':
        yaw = c(60,1,77,.14,96,-1,107,-1,127,.17,144,1)
        if i>CHOICE and who=='dali':
            yaw = c(159,1,172,.27,190,-1,337,-1,356,-.61,381,1)
    pitch = (pitch + 2.65*settle + 1.74*wobble)*yaw
    s,b = receive._base(lean,dip,pitch,2.6*brace+.68*chuckle+peep)
    look = (-.51+.17*abs(glance)+.40*weight+1.38*sleep+.36*chuckle*share)*awake
    # ink.eye uses a rightward rest offset and mixes lateral gaze with
    # eyelid elevation. Limit pupil travel inside both eye sockets.
    px = mix(4.25,4.12*glance,awake)
    gasp = max(pulse(i,at+7,11,19),pulse(i,17+lag,8,18),peep,boss,jolt)
    if target:
        gasp = max(gasp,pulse(i,LAND+10,17,20))
        blink = max(blink,min(1,sleep*1.44))
        if id=='dali':
            # He enjoys the miniature hammer until he sees it swing.
            gasp = max(gasp,c(277,0,283,.76,294,.56,300,0,309,0,314,1,325,.77,337,0))
            blink = max(blink,pulse(i,316,4,10))
    if who=='dali' and not target:
        blink = max(blink,pulse(i,317+lag*.25,4,7))
    smile = (chuckle*share + c(182,0,215,.57,243,0,272,.72,343,.51,364,.87,389,0)
             *target*(1-boss)*(1-sleep))*(1-gasp)
    if id=='aliu':
        smile = max(smile,c(42,0,51,.88,99,.95,128,0))
    s.update(look=look,alert=(px-4.25+1.03*look)/.64,yaw=yaw,
             brow=awake*(.79+.21*bob-.99*weight+.61*peep-.94*sleep+boss-.84*chuckle*share),
             blink=blink,helmet=1.93*bump-.62*peep+.56*sleep+.73*settle+.57*wobble,
             smile=smile,gasp=gasp,yawn=sleep*.76,mouth=.66*weight*(1-gasp))
    reach = .72*brace + .53*peep + .24*tease + .42*boss + .64*jolt
    wave = c(316+lag,0,336+lag,.68,347+lag,1,362+lag,.71,390,0)
    shrug = c(8+lag,0,23+lag,.37,69,.23,134,.4,193,.19,232,.61,250,.17,282,.33,360,.13,395,0)
    near = (.48*reach + .79*chuckle*share + .29*shrug + .73*boss + .82*sleep)
    nx = 14.6 + 17*near - 6.1*reach + .17*lean + 2.2*kick - 2.6*boss
    ny = 75.66 - 15*near - 10*reach + .62*dip + 4.1*boss
    fx = 67.4 + 6.4*reach + 6.2*shrug + .17*lean + (2.8+2.66*sin(.42*i+lag))*wave
    fy = 76.16 - 15*reach - 8.3*shrug - (20+2*sin(.39*i+lag))*wave + .51*dip
    receive._arms(s,b,(.37*(nx-14.6)-reach,.22*(ny-75.66)+.53*dip,nx,ny,-47*near-18*reach),
                       (.41*(fx-67.4)+.21*lean,.37*(fy-76.16)+.43*dip,fx,fy,22*reach+18*wave))
    return s,b


def crown(id,i,who,point=(-2.35,-25.75)):
    # Both contacts include the spring of the helmet and head rotation.
    s,b = actor(id,i,who)
    a = 2.35+.6*s['turn']
    u,v = rotate(*point,a)
    x,y = receive._head(s,b,u-1,v-.48+s['helmet'])
    return cards.centres[id]+side(id)*(x-40),y,side(id)*(s['pitch']+a)


def egg(i,who):
    # The flight and compressed poses meet at a common *bottom* anchor.
    # Only clamp the egg to the moving cap during the actual contact.
    start,x0,y0 = 11,204,-62
    for n,(id,hit,last) in enumerate((*TAPS,(who,LAND,CRACK))):
        if i<hit:
            x,y,_ = crown(id,hit,who)
            t = max(0,(i-start)/(hit-start))
            if n==0:
                return mix(x0,x,t),mix(y0,y,t*t),mix(-24,0,t),0
            h = (0,70,48,41)[n]
            roll = (0,-360,360,0)[n]*t
            if n==3:
                roll = (1 if who=='laojiao' else -1)*sin(2*pi*t)*28
            return mix(x0,x,t),mix(y0,y,t)-4*h*t*(1-t),roll,0
        if i<=last:
            x,y,a = crown(id,i,who)
            spring = pulse(i,hit+3,3,3)
            if n==3:
                y -= 4.7*max(0,1-((i-hit-12)/6)**2)
                spring += .32*pulse(i,216,2,4)
                a = curve(i,198,0,206,-8,213,5,218,0,222,-12,226,10,230,-4,233,0,
                          237,13,240,-11,243,2)
            else:
                a = (-1 if n==0 else 1)*9*spring
            return x,y,a,spring
        start = last
        x0,y0,_ = crown(id,last,who)


def shell(a,scale,spring,crack,half=0):
    p.move(0,0,0,scale*(1+.11*spring),scale*(1-.12*spring))
    p.move(0,-14.8,a)
    seam = [(-14,-1),(-8,-4),(-4,1),(0,-4),(5,0),(8,-4),(14,0)]
    if half:
        clip = p.sk.Path()
        clip.moveTo(*seam[0])
        for pt in seam[1:]+[(16,17*half),(-16,17*half)]:
            clip.lineTo(*pt)
        clip.close()
        p.ctx.clipPath(clip,doAntiAlias=True)
    p.path('6ecac6',[0,-15,(6,-15,12,-4,12,3),(12,18,-12,18,-12,3),(-12,-4,-6,-15,0,-15)],1.8)
    p.path('fff4ce',[-1,-14,(5,-14,10,-5,9,4),(6,15,-11,11,-11,3),(-11,-5,-6,-14,-1,-14)])
    p.oval('fffbeb',-2,-3,6,8)
    for x,y,w,h in ((-6,4,3.8,3.3),(4,-6,3.3,4),(7.3,6.1,2.2,2.5),(-2,-11,1.7,1.85)):
        p.oval('108294',x,y,w,h)
        p.oval('3bdabd',x-.53,y-.64,w*.74,h*.68)
    p.oval('ffffff',-5.8,-6,1.6,2.42)
    p.box('ffffff',-8,-3,2,2)
    if crack>0:
        p.ctx.save()
        p.ctx.clipRect(p.sk.Rect.MakeLTRB(-11,-7,-11+22*crack,6))
        p.line(p.INK,1.56,*seam[0],*seam[1:])
        p.ctx.restore()
    p.end()
    p.end()


def feather_wing(spread):
    # Fold the three primary feathers about the shoulder as the wing lifts.
    p.move(0,0,-29*spread)
    p.path('e99131',[0,-4,(5,-6,11,-5-spread*3,13,-7-spread*4),
                     (14,-4,12,-1,10,0),(13,-1,13,2,8,4),
                     (11,6,1,8,-2,4),(-5,2,-5,-2,0,-4)],1.5)
    p.path('ffda41',[-1,-3,(5,-6,10,-4-spread*3,12,-5-spread*4),
                     (10,1-spread*2,5,-1,4,1),(6,2,9,0,10,1),(3,6,-3,4,-1,-3)])
    p.line('fff6ad',1.6,0,-2,(5,-4,7,-2,10,-4-spread*3))
    p.end()


def cap(who):
    shadow,base,light = {
        'dali':('dc761a','ffbd19','fff193'),
        'aliu':('224b99','418de6','a7dfff'),
        'laojiao':('ad2130','f74931','ffab78')
    }[who]
    p.path(shadow,[-15,3,(-16,-13,13,-12,14,1),(3,-2,-8,4,-15,3)],1.7)
    p.path(base,[-13,2,(-12,-9,9,-11,12,-1),(0,-2,-12,4,-13,2)])
    p.line(light,2.25,-11,-2,(-7,-8,3,-7,6,-6))
    p.poly(base,-4,-7,(2,-12,6,-8,7,-2),(3,-2),(2,-6,1,-7,-4,-7),sw=1.4)
    p.path(shadow,[-16,3,(-9,-.5,10,-4,16,-1),(21,1,19,4,15,3),
                   (9,1,-6,4,-15,6),(-17,6,-18,5,-16,3)],1.5)
    p.line(light,1.66,-14,3,(-3,0,8,-2,14,0))


def bubble():
    p.oval('bf89ecff',10.25,-1.8,10.66,9.82,1.4)
    p.line('ebffff',2.25,4,-6,(7,-11,12,-10))
    p.box('ffffff',13,-7,2,2)


def chick(i,who):
    # Webbed feet stay on the enamel. Compress the chest, then drag the bill
    # and the brim behind the shrug. Wings rotate around separate shoulders.
    c = lambda *v: curve(i,*v)
    sleep = c(264,0,280,.36,290,.95,301,.83,316,1,322,1,326,0) if who=='aliu' else 0
    sneeze = pulse(i,327,5,7) if who=='aliu' else 0
    thump = sum(pulse(i,t,6,9) for t in KNOCKS) if who=='dali' else 0
    whisker = c(263,0,271,1.21,279,.93,287,1,326,1,338,0) if who=='laojiao' else 0
    flutter = c(243,0,249,1,258,.23,266,0,315,0,331,.31,338,1)
    flap = .54+.48*sin((i-TAKEOFF)*.61)
    air = ease((i-TAKEOFF)/7)
    nod = .48*sin(i*.19)+c(243,5,251,-1,259,2,266,0,325,0,333,3.1,340,-2,357,0)
    lean = 2*thump + sleep*2.2 + .89*sin(i*.145) - 1.25*whisker
    hip = -10 + 2.2*sleep + 2*thump - 2*sneeze + nod*.48
    head = hip - 7.6 + 3.4*sleep + 1.86*thump - 2.2*sneeze + nod*.56
    tilt = -4 + (5*sin(i*.17)+12*thump + 17*sleep - 9*sneeze + 5*whisker)
    blink = max(pulse(i,254),pulse(i,273),pulse(i,347),thump,sat(sleep*1.34))
    yawn = pulse(i,282,10,10) if who=='aliu' else 0
    # Tiny webbed feet and orange shins curl back in flight.
    for d in (-1,1):
        p.move(d*4.6,-.66,-24*air)
        p.line('aa4725',2.86,0,0,(-d*.86,-6+air*2.25))
        p.path('ff9231',[-2,-2,(1,-4,4,-2,5,.1),(-1,1,-4,1,-2,-2)],1.18)
        p.end()
    p.move(0,hip)
    p.oval('ea882b',0,0,12.1,8.4,1.64)
    p.oval('ffdb38',0,-1,11.42,7.31)
    p.oval('fff3a6',2,2,7.63,4.21)
    p.end()
    # Very round cheeks, tufted down and a projecting beak.
    p.move(lean,head,tilt)
    p.path('f1982e',[-14,-1,(-15,-18,14,-17,14,-1),(17,2),(14.5,2.74),
                   (17,5),(13,5),(10,14,-10,14,-13,6),(-17,5),(-14,2),
                   (-17,1),(-14,-1)],1.56)
    p.oval('ffdf40',-.17,-1.4,13.62,10.89)
    p.oval('fff096',1.1,5.9,9.06,3.53)
    for d in (-1,1):
        p.oval('fe8055',1+d*10,4.32,2.51,1.6)
        x = 1.7+d*6.16
        y = .9
        if blink>.71:
            p.line(p.INK,1.83,x-2.35,y,(x,y+2.4,x+2.37,y))
        else:
            p.oval(p.INK,x,y,1.88,2.78*(1-blink))
            p.box('fffbe9',x-.81,y-1.97*(1-blink),1.22,1.36)
    if whisker:
        for d in (-1,1):
            p.move(1.8,4.25,-4 + 4*sin(.47*i),d*whisker,whisker)
            p.path('29203c',[-1,2,(3,-3,7,2,11,-1),(11,4,7,8,1,5)],1.4)
            p.line('55415d',1.04,2,2,(6,3,8,2))
            p.end()
    opening = max(yawn,sneeze,pulse(i,263),.6*flap*air)
    p.move(2,3.6)
    p.oval('e76a25',0,.64,3.58,1.66+3.05*opening,1.17)
    if opening>.05:
        p.oval('8c3035',0,1.16,2.78,opening*2.15)
    p.path('ffa734',[-4,0,(0,-5,3,-1,5,0),(.5,1.44,-1,1.53,-4,0)],1.14)
    p.end()
    p.move(0,-8+.95*nod,-4+2*thump)
    cap(who)
    p.end()
    p.end()
    spread = -.37+.16*sin(.15*i)+flutter*(1.17*flap+.25)-.18*sleep
    for d in (-1,1):
        # Keep the shoulder attached as the right wing reaches out to
        # grip a handle or fan the cards. The other wing counterbalances.
        hold = 0
        if d>0 and who=='dali':
            hold = c(254,0,262,1,319,1,331,0)
        elif d>0 and who=='laojiao':
            hold = c(278,0,290,1,324,1,337,0)
        p.move(10*d,hip+1.23-2*hold-.84*sleep,6*d+5*sleep-5*thump,d*(1-.23*hold),1)
        feather_wing(mix(spread,.13,hold))
        p.end()
    if who=='aliu' and 279<i<324:
        # Soft breathing billows the bubble. Its base stays glued to the beak.
        k = c(279,0,294,.89,303,.63,320,1.14,323,1)
        p.move(lean,head,tilt)
        p.move(5.77,4,-8+sin(i*.16)*7,k,k)
        bubble()
        p.end()
        p.end()


def mallet(i):
    c = lambda *v: curve(i,*v)
    k = c(254,0,262,1.07,266,1,319,1,331,0)
    if k<=0:return
    # A second contact on the curved dome, to the right of the crest.
    # Pivot around the wrist until impact and follow the enamel on recoil.
    dx,dy = rotate(15,9.1,37.5)
    strike = c(254,-64,267,-97,274,-76,281,-13,282,0,284,0,292,-63,
               301,-112,306,-93,312,-16,313,0,316,0,322,-65,330,-79)
    wind = ease(-strike/92)*ease(k/.78)
    p.move(HAMMER_POINT[0]+2.35-dx+4*wind,HAMMER_POINT[1]+25.75-dy-3*wind,37.5+strike,k,k)
    p.box('d17730',-4,-1.7,20,3.4,1,1.37)
    p.box('ffda78',-3.44,-1.07,18,1.28,.41)
    p.box('6a6781',9.62,-8.68,10.76,17.1,1.5,1.69)
    p.box('bec8d9',11.74,-8,5.94,15,1.1)
    for y in (-9,5.37):
        p.box('f4e6c8',8.71,y,12.58,3.17,.79,1.43)
    p.box('e14231',9.43,-3.62,11.14,6.32,.92,1.23)
    p.box('ffaf63',10.93,-2.83,4.69,1.52)
    p.path('ffcc37',[-4,1,(-3,-5,1,-5,1,-2),(4,-3,5,3,2,4),(-3,5,-4,2,-4,1)],1.26)
    p.end()


def show_hand(i):
    k = curve(i,278,0,290,1.11,299,.95,306,1,324,1,337,0)
    a = curve(i,277,41,291,-16,302,7,321,-4,336,43)
    return a,k


def cheating(i):
    a,k = show_hand(i)
    if not k:return
    p.move(13.5,-8,a,k,k)
    cards._card(7,-10,-9,'spade',.93,.93)
    if i>=301:
        cards._card(16,-7,19,'heart',.93,.93)
    p.oval('e89427',8,0,4.93,3.35,1.4)
    p.oval('ffe05e',8,-.84,4.31,2.5)
    p.end()


def flight(i,who):
    x,y,a = crown(who,min(i,TAKEOFF),who)
    launch = sat((i-TAKEOFF)/41)
    hop = max(0,1-((i-253)/10)**2)
    k = curve(i,CRACK,.38,249,.92,256,1.05,264,1,360,1,374,0)
    x += side(who)*(108*launch**1.44)
    y -= 15*hop + 57*(2*launch-launch*launch) + 2.37*sin(launch*6*pi)
    y -= .64
    a = mix(a,side(who)*9,ease(launch*4))
    return x,y,a,k


def heart(i):
    # The old card cheat has a matching heart hidden in his brim. It
    # somersaults over the hatchling and lands exactly beside the spade.
    who = 'laojiao'
    s,b = actor(who,min(i,277),who)
    u,v = receive._head(s,b,-15,-6+s['helmet'])
    x,y = cards.centres[who]-(u-40),v
    a = -s['pitch']-18
    if i<=277:
        return x,y,a,curve(i,266,0,274,.96,277,.87)
    cx,cy,tilt,scale = flight(301,who)
    wrist,k = show_hand(301)
    u,v = rotate(16*k,-7*k,wrist)
    dx,dy = rotate(-(13.5+u)*scale,(-8+v)*scale,tilt)
    t = (i-277)/24
    return (mix(x,cx+dx,t)+90*sin(pi*t)*(1-t)**2,mix(y,cy+dy,t)-4*67*t*(1-t),
            mix(a,tilt-wrist-19+360,t),mix(.87,.93*k*scale,t))


def burst(elapsed,n=6,size=1):
    # Hand placed forked rays with a warm centre in the same ink as the hats.
    t = sat(elapsed/15)
    for j in range(n):
        a = (j+.5)*pi/n
        r = 12+20*(1-(1-t)**2)
        x,y = cos(a)*r,-sin(a)*r+9*t*t
        if j%2:
            forge._glint(x,y,size*(1-t))
        else:
            k = (1-t)*size
            p.move(x,y,90-degrees(a),k,k)
            p.poly('ffba2c',-2,-5,(2,-5),(.8,4),(-.67,4),sw=1.08)
            p.box('fff4b1',-1,-4,2,2)
            p.end()


def doze(i):
    for j,t in enumerate((281,301)):
        if t<i<t+29:
            u = (i-t)/29
            k = .88*sin(u*pi)
            p.move(-18-12*u,-26-18*u,-14+6*j,k,k)
            for color,w in ((p.INK,4.28),('fff6ce',2.07)):
                p.line(color,w,-4,-5,(4,-5),(-4,5),(4,5))
            p.end()
    if 323<i<337:
        p.move(20,-10)
        burst(i-323,5,.74)
        p.end()


def props(i,who,add):
    def part(name,z,x,y,draw,angle=0,scale=1,mirror=1):
        if scale<.01:return
        left,top = round(x)-56,round(y)-65
        def place():
            p.move(x-left,y-top,angle,scale*mirror,scale)
            draw()
            p.end()
        add(name,z,place,left,top,112)
    if 0<i<=CRACK:
        x,y,a,spring = egg(i,who)
        k = curve(i,0,0,7,1.05,12,1)
        crack = curve(i,220,0,225,.51,235,.57,240,1)
        part('prop_egg',9,x,y,lambda:shell(a,k,spring,crack))
        if i<17:
            def arrival():
                for j,(dx,dy) in enumerate(((-19,-12),(18,-6),(-18,7),(23,1))):
                    forge._glint(dx,dy,pulse(i,5+2*j,5,6))
            part('prop_fx_arrive',12,x,y,arrival)
    for _,t,_ in (*TAPS,(who,LAND,0)):
        if t<=i<t+13:
            x,y,_,_ = egg(t,who)
            part('prop_fx_hit',8,x,y,lambda:burst(i-t,6,.93))
    if CRACK<i<CRACK+25:
        t = (i-CRACK)/25
        x,y,_ = crown(who,CRACK,who)
        # The top flies off first. The lower shell clears the hatchling's
        # ankles on the hop, leaving the boot socket free on landing.
        for d in (-1,1):
            u = sat((t-(.12 if d>0 else 0)) / (.88 if d>0 else 1))
            h = 28 if d>0 else 47
            k = 1-ease((u-.43)/.57)
            part('prop_lid' if d<0 else 'prop_cup',8 if d<0 else 13,
                 x+d*side(who)*(55*(1-(1-u)**1.37)),y-4*h*(1-u)*u,
                 lambda:shell(d*side(who)*148*u,k,0,1,d))
        if i<CRACK+15:
            part('prop_fx_crack',16,x,y-15,lambda:burst(i-CRACK,8,1.36))
    if CRACK<i<374:
        x,y,a,k = flight(i,who)
        def perch(name,z,draw):
            part(name,z,x,y,draw,a,k,side(who))
        perch('prop_chick',10,lambda:chick(i,who))
        if who=='dali' and 254<i<331:
            perch('prop_mallet',12,lambda:mallet(i))
            for at in KNOCKS:
                if at<=i<at+12:
                    u,v,_ = crown(who,i,who,HAMMER_POINT)
                    part('prop_fx_ding',14,u+2,v,lambda:burst(i-at,5,1.06))
        if who=='aliu' and 281<i<337:
            perch('prop_fx_zz',14,lambda:doze(i))
            # His own bubble lags the chick's by half a breath.
            s,b = actor(who,i,who)
            u,v = receive._head(s,b,13.66+1.25*s['turn'],7.45)
            u += cards.centres[who]-40
            if i<326:
                size = curve(i,282,0,297,1,306,.71,322,1.16,325,1.04)
                part('prop_fx_nap',14,u,v,bubble,16+5*sin(.17*i),size)
            else:
                part('prop_fx_pop',14,u+14,v+1,lambda:burst(i-326,5,.8))
        if who=='laojiao' and 266<i<301:
            u,v,t,size = heart(i)
            part('prop_heart',9 if i<289 else 13,u,v,lambda:cards._card(0,0,0,'heart'),t,size,-1)
        if who=='laojiao' and 278<i<337:
            perch('prop_pair',12,lambda:cheating(i))
    if TAKEOFF<i<388:
        # A short feather trail follows the final, steeper flight.
        for n,t in enumerate((337,344,352,361,367)):
            if t<i<t+20:
                x,y,_,_ = flight(t,who)
                u = (i-t)/20
                def feather():
                    p.path('ffef95',[-6,-2,(-4,-4,4,-4,6,0),(3,2,-2,4,-6,-2)],1.12)
                    p.line('d77b29',1.06,6,0,(-2,-1))
                part('prop_fx_down'+str(n),9,x+5*sin(u*pi*2+n),y-7+18*u,
                     feather,-36+131*u,1-u)


def layers(id,i,who):
    if i in (0,LENGTH-1):
        return cards.layers(id,'open',0)
    out = {}
    def add(key,z,paint,left,top,width):
        im = p.render(width,0,paint)
        box = im.getbbox()
        if not box:return
        l,t,r,d = box
        assert 0<l and 0<t and r<width*2 and d<204,(id,i,who,key,box)
        x,y = left*2+l,top*2+t
        assert x>-232 and y>-200 and x+r-l<612 and y+d-t<204,(id,i,who,key,x,y,r-l,d-t)
        out[key] = im.crop(box),x/2,y/2,z
    if id=='props':
        props(i,who,add)
    else:
        s,b = actor(id,i,who)
        center = cards.centres[id]
        def body():
            p.move(66,2,0,side(id),1)
            p.move(-40,0)
            pickup.draw(p,b,s)
            p.end()
            p.end()
        def shade():
            p.move(66,0,0,side(id),1)
            cards._shadow()
            p.end()
        add('prop_shadow_'+id,1,shade,center-66,0,132)
        add(id,3 if id=='aliu' else 4,body,center-66,-2,132)
    return out


def turn_aliu():
    # Reuse the three-quarter, frontal and reverse planes of the turn rig
    # without losing the expression channels of the usual seated portrait.
    profile,helmet = p.face,p.helmet
    def look(head,s):
        yaw = s.get('yaw',1)
        if yaw==1:
            return profile(head,s)
        gaze = 4.25-1.03*s['look']+.64*s['alert']
        identities._portrait(True,*head,yaw,s['pitch'],s['helmet'],gaze,
                             s['look'],s['blink'],s['brow'],s)
    def brim(s):
        if s.get('yaw',1)==1:
            return helmet(s)
        turn._cap(p,abs(s['yaw']),s['helmet'])
    p.face,p.helmet = look,brim


def pack(skin):
    id = 'dali' if skin=='night' else skin
    identities.install('dali' if skin=='props' else id)
    if skin=='night':
        night.night_shift()
    if skin=='aliu':
        turn_aliu()
    folder = res/'Hatch'/skin
    bank = Bank(folder)
    tracks = {}
    for who in ROUTES:
        frames = tracks[who] = []
        if who!=ROUTES[0]:
            frames.extend(tracks[ROUTES[0]][:CHOICE+1])
        for i in range(len(frames),LENGTH):
            pieces = [dict(name=k,id=bank.add(im,True),x=round(2*x),y=round(2*y),z=z)
                      for k,(im,x,y,z) in layers(id,i,who).items()]
            frames.append(pieces)
        assert frames[0]==frames[-1]
    bank.close()
    dump(folder/'tracks.json',tracks)


if __name__=='__main__':
    pack(sys.argv[1])
