"""A-Liu and Lao Jiao share worker joints, but have their own drawings.

Call install(characterID) before rendering a batch. The same face and jacket
paths are used throughout the turn, with an explicit front and profile pose.
"""
import night
import ink as p
import turn, pickup, thumb, character
from performance import mix, ease

# Keep the contact geometry of the worker's helmet, sleeves, boots and hands.
# Change the enamel, cuff, trousers and leather on the vector paths themselves.
_PAINT = {
    'aliu': {
        'f19911':'2751ad', 'ffc526':'3f87d5', 'ffe870':'64aff5',
        'ffef99':'a5d9fe', 'ffe993':'8ac3f5', 'fffbe0':'c9e9ff',
        'd77611':'1d4287', 'ffc328':'488de1', 'fff195':'a2d1fa',
        'd77713':'1b407f', 'e58a10':'214d9e', 'e88709':'224b99',
        'ffbc1d':'427dd8', 'fff59e':'74bbfa', 'fffadd':'b5e4ff',
        'd19869':'344469', 'f4d6aa':'445c84', 'fff0ce':'637faa',
        'ffe4bc':'6688b7', 'fff9dd':'85a4c9', 'deb58b':'566998',
        'ffefcd':'a9c0d8', '2f3668':'384f79', '37488a':'496898',
        '232549':'242d51', '242d60':'2f436e', '465da0':'6e91c0',
        '364279':'536d99', '854433':'6e4140', 'ac6140':'ad7161',
    },
    'laojiao': {
        'f19911':'c3242a','ffc526':'f44830','ffe870':'ff7154',
        'ffef99':'ff9a72','ffe993':'ff8765','fffbe0':'ffbc8e',
        'd77611':'aa1d2a','ffc328':'f34a2d','fff195':'ffac75',
        'd77713':'ae2029','e58a10':'c32924','e88709':'b31d28',
        'ffbc1d':'ef3931','fff59e':'ff8763','fffadd':'ffd096',
        '2f3668':'2a4072','37488a':'375ba0','232549':'192447',
        '242d60':'232e63','465da0':'4c77bc','364279':'455f8d',
    }
}
_original = p.rgba, turn._tint, p.face, turn._head, p.body, turn._body
_limbs = p.arm, p.leg, turn._arm, turn._leg
_gestures = character.draw_ready, character.draw_nap
_helmet, _cap = p.helmet, turn._cap
_pickup, _grin_overlay = pickup.draw, thumb._grin
LID = .60


def _eye(aliu, far, x, y, width, blink, brow, gaze, look, pupil):
    p.move(x, y, 0, width, 1)
    h = 1-.94*blink
    # Half-lidded eyes have a dedicated lower socket and a straight upper lid.
    if aliu:
        p.poly('dd8158', -8,.5, (-7,-8,5,-9,8,-1), (7,4,-4,5,-8,.5))
        p.line('f69c65',1.42,-6,-3.1,(-2,-7.3,4,-6.45,6,-3.5))
        p.poly('9b5260',-7,0,(-6,8.82,5,10,7,.4),(0,1))
        p.line('cf8279',1.41,-4.4,4.84,(-1.7,6.51,1.2,6,3,5.21))
        p.move(0,0,0,1,h)
        p.path('fff3d9',[-7.6,-2.43,(7.55,-2.91),(7.5,5.83,-6.2,6.41,-7.6,-2.43)],1.02)
        p.poly('ffe0bd',-6.36,-1.62,(6.83,-2.13),(6.6,-1.16),(-6.36,-.48))
        p.end()
    else:
        p.move(0,0,0,1,h)
        p.oval('ffe1ba',0,0,7.65,6.13,1.16)
        p.oval('fff6dc',.24,.46,7.04,5.16)
        p.end()
    if pupil:
        p.move(0,0,0,1,h*(LID if aliu else 1))
        p.oval(p.INK,gaze,look,2.05,2.34)
        p.box('fffdec',gaze-.15,look-1.86,.9,.94)
        p.end()
    if aliu:
        p.line(p.INK,1.31,-7.66,-2.43*h,(7.77,-2.91*h))
    if blink>.54:
        p.line(p.INK,1.29,-7,-.1,(-3,1.7,4,1.64,7,-.4))
    if aliu:
        p.move(0,-7.65-.98*brow,(-1 if far else 1)*(-5-7*brow),-1 if far else 1,1)
        p.poly(p.INK,-6,.6,(-2,-2.55,2,-2.31,5,-2.07),(5,-.36),(-1,-.67,-4,.77,-6,.6))
    else:
        p.move(0,-4.96-1.26*brow,(-1 if far else 1)*(16-14*brow),-1 if far else 1,1)
        p.poly(p.INK,-9,-1.43,(-2,-3.24,3,-2.44,8,-1.43),(7.3,2.73),
               (2.21,2.37),(-1,-.23,-7,.51,-9,1.25),sw=.56)
    p.end()
    p.end()


def _grin(smile, effort, yawn, q):
    # The corners recede as the lower jaw opens. Keep both rows inside
    # the lips as the grin opens and the lower teeth fall out of view.
    g=ease(yawn)
    c=turn._at(g)
    end=-.84*q
    top=1.31+.71*smile-2.23*effort
    base=5.21+1.64*smile-1.52*effort
    p.move(0,.24,-7.5*q)
    p.path('5a2837',[*c((-8.6,-.62-end),(-6,.7)),
        c((-3,top,4,top,8.6,-.62+end),(-6,-6,6,-6,6,.7)),
        c((6.84,base,-4.51,base+.86*q,-8.6,-.62-end),(6,10.71,-6,10.71,-6,.7))],1.41)
    p.poly('fff8db',*c((-6.94,.21-.39*end),(-5,-.27)),
        c((-3,top+.84,3,top+.73,7.06,-.13+.39*end),(-4,-4.46,4,-4.46,5,-.27)),
        c((4,base-1.83,-3.7,base-.71,-6.94,.21-.39*end),(2,-.83,-3,-.83,-5,-.27)))
    if g>.01:
        p.move(0,mix(1.43,5.42,g),0,g,g)
        p.poly('ef7064',-4.2,-.14,(-2.8,-2.71,2.82,-2.57,4.14,-.26),
               (2.07,2.01,-1.89,2.06,-4.2,-.14))
        p.end()
    if g<.99:
        for x in (-4.17,0,4.17):
            p.line('945d59',.81*(1-g),x,1.23+.59*smile-g,(x,2.65+.66*smile-2.36*g))
        if q>0: p.line(p.INK,1.27*(1-g)*q,7.54,-2.21,(9.72,-.48))
    p.end()


def _gasp(g):
    p.oval('752c3a',0,.44,4.36,g*3.17+.72,1.45)
    p.oval('f17569',0,g*1.94+.42,2.82,.86*g)


def _whiskers(q, smile, effort, gasp):
    p.move(0,.47*smile)
    if gasp>0:
        _gasp(gasp)
    elif effort>.03:
        p.path('722b39',[-8,1,(-3,-1,6,-1,8,1),(9,2+5*effort),
                         (1,1+2*effort,-3,1+2*effort,-8,2+5*effort)],1.47)
        p.line('f47762',1.35,-6,1+3.96*effort,(-3,1+2*effort,3,1+1.71*effort,6,1+3.47*effort))
    else:
        p.line(p.INK,1.7,-7,2.45-2*smile,(-2,.5+5*smile,4,-.27+5.15*smile,8,.44))
    for d in (-1,1):
        p.move(0,-6.18,-3*q,d*(1-d*.115*q),1)
        p.path('1f1b32',[-.51,-1.1,(3.14,-3.74,8.67,-2.88,11.52,-.06),
                          (14.12,1.82,15.46,5.55,15.86,8.02),
                          (10.11,4.05,4.52,5.84,1.46,3.82),
                          (-.48,2.65,-.92,1.02,-.51,-1.1)],1.61)
        p.poly('383049',1.43,-.12,(6.43,-2.38,11.44,.46,12.33,3.54),
               (7.71,.81,5.71,1.31,2.19,2.07))
        p.end()
    p.end()


def _hair(q):
    # Split forelock, a curl in front of the near ear, and uneven wisps
    # sticking out from under the rim on the far side.
    p.move(4*q, -.95+1.2*q)
    p.poly('262440',-18,-7,(-10,-11),(12,-12),(5,-2),
           (3,-5),(-2,.68+1.15*q),(-.25,-5),(-12,.27+1.69*q),(-9,-6),(-16,.78),sw=1.31)
    p.poly('423a59',-8,-8,(-3,-10),(2,-9),(-5,-6))
    p.end()
    for d in (-1,1):
        p.move(d*21+5.51*q,1.5-1.72*d*q,0,d,1)
        p.poly('242039',-3,-10,(3,-6),(8.24,1),(4.18,.42),(6.43,6.41),
               (2,3.62),(1.21,9.33),(-2.68,4.15),(-1,-.6),sw=1.44)
        p.poly('413a5d',-.3,-4,(2,-4),(4,.13),(2,-1),(.47,2))
        p.end()


def _portrait(aliu,x,y,yaw,roll,drop,eye,look,blink,brow,s=None):
    side=1 if yaw>=0 else -1
    q=abs(yaw)
    c=turn._at(q)
    t=0 if s is None else s['turn']
    p.move(x,y,roll,side,1)
    # Narrow, rounded jaw on A-Liu. Broader cheeks on Lao Jiao.
    p.move(0,0,0,.91 if aliu else .985,1)
    p.path('e07744',[*c((-24,1),(-23,7)),
        c((-25,-12,-16,-18,0,-18),(-26,-9,-14,-18,1,-18)),
        c((16,-18,25,-12,24,1),(17,-18,24,-10,26,-2)),
        c((28,12,25,20,16,23),(34,5,37,17,29,21)),
        c((7,27,-7,27,-16,23),(23,25,8,27,-7,24)),
        c((-25,20,-28,12,-24,1),(-20,22,-23,17,-23,7))],2.1)
    p.poly(p.SKIN,*c((-22,2),(-19,10)),c((-21,-16,21,-16,22,2),(-18,-12,17,-17,25,-1)),
           c((26,13,24,20,12,22),(34,6,35,16,27,20)),
           c((-4,27,-28,22,-22,2),(15,25,-19,25,-19,10)))
    p.poly('ffbf7d',*c((-18,7),(-6,7)),c((-8,4,10,4,18,7),(9,6,28,1,30,10)),
           c((21,14,16,20,0,22),(32,15,27,20,13,21)),
           c((-14,21,-20,15,-18,7),(1,22,-5,17,-6,7)))
    p.end()
    for d in (-1,1):
        visibility=1 if d<0 else 1-ease(q/.63)
        if visibility<.1: continue
        p.move(d*22+2*q,8+3*q,0,-d*visibility,visibility)
        p.poly('28253f',-4,1,(-5,-15,2,-23,10,-22),(13,-15),
               (6,-11,8,-2,9,-.27),(4,.2),sw=1.52)
        p.path(p.SKIN,[2,5,(-8,8,-10,-5,-3,-6),(.3,-7,3,-4,4,-1),(4,3)],1.8)
        p.oval(p.SKIN,3,2,2.8,3.1)
        p.poly('d86d3a',-4,1,(-5,-5,1,-4,1,1.9),(-2,3))
        p.line('ffcf8e',1.08,-5,-2,(-4,-4,-2,-4))
        p.end()
    if aliu: _hair(q)
    p.move(1.25*t,.98)
    for f in (1,0):
        u,v=c((10.55 if f else -10.55,.2),(18.55,-.94) if f else (.25,.38))
        _eye(aliu,f,u,v,mix(.955,.8 if f else 1,q),blink,brow*(1-.54*q*f),
             side*eye,-.72+look*3.26,s is None or s.get('pupil',True))
    for d in (-1,1):
        if d>0 and q>.74: continue
        for j in range(3):
            u=mix(19,10,q)-j*2.5
            p.line('ee7548',1.38 if d<0 else 1.38*(1-ease(q/.74)),d*u,7.28,(d*(u-1.78),8.73))
    smile=0 if s is None else s.get('smile',0)
    effort=0 if s is None else s.get('mouth',0)
    p.move(12*q,12.37+.52*brow,1.7*brow)
    gasp=0 if s is None else s.get('surprise',0)
    if aliu:
        _grin(smile,effort,max(gasp,0 if s is None else s.get('yawn',0)),q)
    else:
        _whiskers(q,smile,effort,gasp)
    p.end()
    p.move(11.25*q,5.47,0,1 if aliu else 1.27,1 if aliu else 1.23)
    p.oval('ee7d46',0,.54,3.67,2.53)
    p.oval('ff9a55',0,-.12,3.34,2.24)
    p.oval('ffcd8a',-.43,-.89,1.31,.82)
    p.end()
    p.end()
    if s is None:
        turn._cap(p,q,drop)
    else:
        p.helmet(s)
    p.end()


def _jacket(aliu,x,y,roll,yaw,offset=0):
    p.move(x,y,roll)
    p.path('314267' if aliu else 'bd662f',[-20,-2,(-25,-15,-21,-27,-12,-29),
           (12,-29),(19,-28,24,-10,20,-2),(5,4,-9,5,-20,-2)],2.14)
    p.poly('55749b' if aliu else 'ffefd2',-20,-9,(-23,-21,-17,-28,-12,-27),
           (12,-27),(20,-20,19,-14,19,-11))
    p.path('334673' if aliu else '202e5a',[-22,-10,(-11,-9,10,-12,21,-11),
           (23,-6,22,.5,18,3),(4,9,-14,7,-22,2)],1.83)
    p.poly('496797' if aliu else '32518d',-21,-9,(-6,-8,11,-12,20,-10),
           (22,-5,19,2,14,2),(-1,5,-20,4,-21,-1))
    p.move(3.42*yaw+offset,0,0,1-.047*yaw*yaw,1)
    p.poly('28364b' if aliu else 'fceacc',-12,-21,(11,-22),(9,-7),(-9,-7),sw=1.38)
    for d in (-1,1):
        p.move(0,0,0,d,1)
        p.poly('92aac3' if aliu else 'ffedbf',0,-16,(6,-24),(9,-20),(5,-13),sw=1.17)
        p.end()
    p.path('4f2d31',[-20,-8,(-3,-6,11,-10,18,-10),(19,-4),(3,1,-17,1,-20,-2)],1.68)
    p.box('a7a69f',-5.84,-8.57,11.68,8.85,1.24,1.44)
    p.box('482735',-3.63,-6.65,7.45,4.72,.51)
    p.box('f2e5b7',-4.41,-8,5.41,1.22)
    for d in (-1,1):
        p.move(0,0,0,d*(1-.13*d*yaw),1)
        if aliu:
            p.poly('405a84',8,-26,(16,-28),(20,-15),(20,-1),(6,-2),sw=1.46)
            p.poly('6488ad',8,-21,(16,-22),(18,-13),(18,-5),(8,-5))
            p.poly('39577c',9,-14,(18,-14),(17,-7),(12,-6),(9,-7),sw=.98)
            p.line('c0d5db',1.44,10,-13,(17,-13))
            p.box('e66241',13,-18,2.44,5,.36)
        else:
            p.path('de551b',[7,-26,(14,-28),(24,-18,23,-5,21,1),
                   (17,4,13,5,7,5),(5,-6,6,-14,7,-26)],1.89)
            p.poly('ff831a',8,-22,(16,-23),(21,-13,21,-5,19,1),(9,3),(7,-7))
            p.poly('fff0c9',7.18,-8.81,(14,-9,19,-11,21,-13),
                   (21,-7),(16,-4.61,11,-3.8,7.51,-3.64))
            p.line('ffc348',1.04,9,-17,(9,-11))
        p.end()
    p.end()
    p.end()


def install_art(key):
    """Resolve the short animation-bank key to one character and costume."""
    if key=='props':
        install('dali')
        return key,'classic'
    night_art={'night':'dali','star':'xiaoman','indigo':'aliu','ember':'laojiao'}
    who,skin=(night_art[key],'night') if key in night_art else (key,'classic')
    if who=='xiaoman':
        # Her module captures the original brushes on its first import.
        install('dali')
        import xiaoman
        xiaoman.install(skin)
    else:
        install(who)
        if key=='night':
            night.night_shift()
        elif skin=='night':
            import shifts
            shifts.install(who)
    return who,skin


def install(characterID):
    """Choose one drawing set for the next render, restoring Dali on request."""
    rgba,tint=_original[:2]
    p.helmet,turn._cap=_helmet,_cap
    p.arm,p.leg,turn._arm,turn._leg=_limbs
    character.draw_ready,character.draw_nap=_gestures
    if characterID=='dali':
        p.rgba,turn._tint,p.face,turn._head,p.body,turn._body=_original
        pickup.draw,thumb._grin=_pickup,_grin_overlay
        return
    colors=_PAINT[characterID]
    aliu=characterID=='aliu'
    p.rgba=lambda h:rgba(colors.get(h,h))
    turn._tint=lambda a,b,t:tint(colors.get(a,a),colors.get(b,b),t)

    def profile(head,s):
        gaze=4.25-1.03*s['look']+.64*s['alert']
        gaze=max(-4.53,min(4.53,gaze))
        _portrait(aliu,*head,1,s['pitch'],s['helmet'],gaze,s['look'],s['blink'],s['brow'],s)

    # Dali draws an extra smile and gasp on top of his base face. These
    # workers already express them where their own lips and whiskers sit.
    pickup.draw=lambda ink,b,s:_pickup(ink,b,dict(s,gasp=0,surprise=s.get('gasp',0)))
    thumb._grin=lambda ink,b,s:None
    p.face=profile
    turn._head=lambda ink,*args:_portrait(aliu,*args)
    p.body=lambda b,s:_jacket(aliu,*b['spine'][0],s['lean']*.81,1,3.7*s['turn']+1.25*s['sway'])
    turn._body=lambda ink,*args:_jacket(aliu,*args)
