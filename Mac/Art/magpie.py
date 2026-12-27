"""啾啾，执拗地把信件折成纸飞机的小蓝鹊。"""
from dataclasses import dataclass
from math import sin, cos, pi, radians, atan2, degrees, hypot
import ink as p
from performance import curve, ease, mix
from post import INK, blend, eye, glint, paper

ID = 'pip'
NAME = '啾啾'
TRICK = '信封滑翔机'
RELEASE = 192


@dataclass
class Bird:
    x: float = 43
    y: float = 50
    tilt: float = -3
    turn: float = .25
    up: float = 0
    gaze: float = .31
    lid: float = 0
    grin: float = .29
    chirp: float = 0
    cap: float = 0
    press: float = 0
    flap: float = 0
    wave: float = 0
    grip: float = 0
    tail: float = 0
    scarf: float = 0
    air: float = 0
    tuck: float = 0
    sx: float = 0
    sy: float = 0
    spin: float = 0
    size: float = 0
    fold: float = 0
    glint: float = 0


def _socket(a, x, y):
    theta = radians(a.tilt)
    x *= 1+.026*a.press
    y *= 1-.097*a.press
    return a.x+x*cos(theta)-y*sin(theta), a.y+x*sin(theta)+y*cos(theta)


def _cap(a):
    p.move(-1+2.52*a.turn, -15+a.cap, -5)
    # Piped cap with a gold wing badge. The bill sits in front of the band.
    p.path('272762', [-20, 0, (-29, -7, -12, -15, -1, -14),
           (12, -16, 23, -9, 20, -2), (18, 2), (-14, 4)], 2, INK)
    p.poly('305bd5', -20, -4, (-22, -9, -10, -13, 0, -13),
           (10, -14, 20, -9, 19, -5), (11, -9, -11, -4, -18, -1))
    p.line('80caff', 1.65, -18, -6.11, (-16, -8, -10, -10, -7, -10))
    p.line('ffc033', 2.17, -19, .08, (-4, -4, 10, -4, 18, -2))
    p.poly('466eca', -7, 2, (-2, -3, 22, -6, 26, 1),
           (23, 6, 6, 6, -7, 2), sw=1.82, edge=INK)
    p.line('95d5fe', 1.48, 10, -.84, (17, -1.2, 22, -.06, 23, 1.16))
    p.line('6d9de3', 1.13, 12.4, 3.71, (18.2, 3.62, 22.31, 2.23))
    p.poly('ffad20', -9, -7, (-2, -6), (6, -9), (5, -6), (1, -4),
           (1, -1), (-3, .52), (-5, -2), (-9, -3), sw=1.22, edge=INK)
    p.line('fff2a3', 1.53, -6.31, -5.11, (-2, -4), (2.18, -6.51))
    p.box('fff2c5', -3.08, -3.04, 2, 1.76)
    p.end()


def _head(a):
    p.move(a.x, a.y, a.tilt, 1+.026*a.press, 1-.097*a.press)
    p.path('25408e', [-25, -4, (-23, -19, -4, -25, 10, -20),
           (24, -15, 27, -7, 26, 3), (29, 12, 22, 19, 11, 21),
           (-3, 24, -21, 21, -26, 13), (-29, 10), (-25, 9), (-33, 3), (-27, 4),
           (-29, -.72, -27, -4, -25, -4)], 2.04, INK)
    p.poly('2897df', -24, -2, (-21, -13, -8, -23, 9, -17),
           (23, -14, 27, 1, 24, 6), (12, 17, -10, 18, -20, 13),
           (-25, 11), (-21, 10), (-27, 6), (-23, 6))
    p.poly('62d8fc', -20, -4, (-20, -9, -12, -13, -8, -12), (-10, -7), (-17, -4))
    p.line('9cefff', 1.46, -22, -.96, (-18.45, -1.83))
    p.move(3.03*a.turn, -1.56*a.up)
    p.path('b4dbec', [-19, 5, (-20, -9, -9, -13, 1, -5),
           (11, -14, 21, -7, 21, 3), (26, 8, 23, 17, 11, 19),
           (-4, 24, -22, 17, -21, 10), (-23, 7, -19, 5, -19, 5)])
    p.poly('fffde9', -18, 4, (-18, -8, -7, -11, 1, -4),
           (12, -13, 20, -7, 20, 4), (26, 10, 17, 17, 6, 17),
           (-8, 19, -24, 14, -18, 4))
    for d in (-1, 1):
        p.oval('fd8995', d*14.31+1, 8.31, 4.33, 2.3)
        p.line('ffbdac', 1.29, d*13, 7.39, (d*13.84, 8.72))
        eye(d*9.72+1.13, 1.44, a.gaze, a.up, a.lid, a.grin, '2f58af', '67e0f6')
        p.line('30406a', 1.16, d*7+1, -5.7, (d*9.4+1, -7.46, d*12.46+1, -6.77))
    p.move(1.79+1.88*a.turn, 7.04-.5*a.up)
    p.move(0, .76, 0, 1, 1+.84*a.chirp)
    p.poly('de5d24', -5, 0, (1, 7.91, 6.61, .66), sw=1.53, edge=INK)
    if a.chirp > .06:
        p.oval('7e2648', .32, .59, 4.01*a.chirp, 1.79*a.chirp)
        p.oval('ff8b7e', .22, 1.69, 2.26*a.chirp, .81*a.chirp)
    p.end()
    p.poly('ffb62f', -6, .59, (-3.25, -4.61, 4, -4.73, 7.37, -.03),
           (4.05, 2.25, -2.09, 2.02, -6, .59), sw=1.4, edge='63203e')
    p.line('fff2a4', 1.54, -2.71, -.85, (-.6, -2.84, 1.74, -2.02))
    p.end()
    p.end()
    _cap(a)
    p.end()


def _wing(a, side):
    root = (41.34+side*16.32, 70.11-a.air)
    wave = a.wave if side > 0 else .18*a.wave
    tx = 41.34+side*(19.47+8.42*a.flap+7.14*wave)
    ty = 83.09-a.air-15*a.flap-23*wave
    # The two wing tips pinch the actual paper corners and release on launch.
    if a.grip > 0:
        u, v = side*10.18*a.size, 2.16*a.size
        r = radians(a.spin)
        tx = mix(tx, a.sx+u*cos(r)-v*sin(r), a.grip)
        ty = mix(ty, a.sy+u*sin(r)+v*cos(r), a.grip)
    angle = degrees(atan2(root[0]-tx, ty-root[1]))
    d = max(3.7, hypot(tx-root[0], ty-root[1]))
    p.move(*root, angle, side, 1)
    p.path('263d8e', [-5, -.25, (-5, -6, 4, -7, 5.88, -.81),
           (8, d*.63, 5, d+.46, 2.76, d+1.66),
           (1.01, d+3.44, .45, d+.83, .34, d),
           (-2.32, d+2.32, -3.41, d+1.56, -3.67, d-.86),
           (-7, d+.02, -8.26, d*.37, -5, -.25)], 1.84, INK)
    p.poly('2994e2', -4.06, -.12, (-2.34, -6, 5.1, -3.9, 4.82, .89),
           (6.16, d*.67, 4.55, d-.47, 2.92, d), (1, d-1, .29, d-3),
           (-5, d-.38, -5.13, d*.57, -4.06, -.12))
    p.oval('8fe3f8', 1.2, d*.26, 3.05, max(1, d*.16))
    p.line('59c2eb', 1.36, -3.57, d*.52, (-2.91, d*.73))
    p.end()


def _body(a):
    p.move(40, 95-a.air)
    p.move(-12.5, -13, a.tail)
    p.poly('293570', 3, 6, (-12, 4, -21, -10, -21, -20), (-14, -16), (-16, -23),
           (-4, -20, 3, -7, 3, 6), sw=1.91, edge=INK)
    p.poly('3597df', -1, -.63, (-8, -5, -13, -13, -14, -19), (-3, -13, -2, -4, -1, -.63))
    p.line('82e6ff', 1.57, -14, -8, (-11, -7, -8.61, -7.05))
    p.line('6b92de', 1.45, -18.4, -14, (-16.77, -8.54, -12.31, -3.96))
    p.end()
    for d in (-1, 1):
        p.move(1.32+d*10.38, -4-3*a.tuck, d*26*a.tuck, d, 1)
        p.line(INK, 6.48, -1, -9, (-1, 1))
        p.line('f9812f', 3.67, -1, -9, (-1, 1))
        p.poly('f79028', -5, 1.64, (-3, -3, 2, -3.21, 4, -.45),
               (9, .42, 9, 4.07, 6, 4.02), (3.63, 3.44), (1, 4.23), (-4, 4.14), sw=1.49, edge=INK)
        p.line('ffdf66', 1.56, -1.47, -.36, (2.62, .13))
        p.end()
    p.oval('366dd6', .76, -22, 21, 16.77, 2, INK)
    p.oval('fff3da', 3.14, -20, 15.62, 13.28)
    p.line('8fbfe0', 2.14, -6.38, -10.53, (1.62, -6.9, 11, -10.46))
    p.move(-12, -29, a.scarf)
    p.poly('ea3759', 1, -2, (-8, 1.67, -11, -4.55, -18, -5.4), (-14, -.83), (-19, 2.45),
           (-13, 7, -4, 7, 2, 4), sw=1.73, edge=INK)
    p.line('ffac7c', 1.5, -12, .57, (-7, 2.32, -6, 2.26))
    p.end()
    p.box('af254f', -16.63, -34, 35, 15, 5.5, 1.65, INK)
    p.line('ff655d', 3.42, -13.22, -25, (1.19, -19, 15.03, -24))
    p.box('ffb524', -.8, -23.9, 6.44, 6.04, 1.26, 1.5, '6a2536')
    p.box('fff682', .07, -23.1, 2.45, 1.31)
    p.end()


def _draw(a):
    _body(a)
    _head(a)
    paper(a.sx, a.sy, a.spin, a.size, a.fold)
    for d in (-1, 1):
        _wing(a, d)
    if a.glint > .08:
        glint(a.sx-12, a.sy+1.76, a.glint)
        glint(a.sx+9.21, a.sy+6.11, a.glint*.73)


def _idle(i):
    t = 2*pi*i/180
    c = lambda *keys: curve(i, *keys)
    return Bird(y=50-.79*sin(t), tilt=-3-.89*sin(t),
                lid=c(0, 0, 77, 0, 81, 1, 83, 1, 91, 0),
                chirp=c(0, 0, 52, 0, 57, .74, 64, 0, 72, .54, 81, 0),
                gaze=c(0, .31, 34, .31, 43, -.77, 55, -.63, 82, .31),
                tail=c(0, 0, 25, 0, 36, -9, 52, 4, 62, 0),
                scarf=5.18*sin(2*t), cap=.56*sin(t))


def _look(i):
    c = lambda *keys: curve(i, *keys)
    focus = c(0, 0, 4, 0, 20, 1, 35, .92, 48, 1, 68, 0)
    return Bird(x=43+2.64*focus, y=50-3.01*focus, tilt=-3-6.33*focus,
                gaze=.31+c(0, 0, 6, .83, 42, .61, 53, -.3, 65, 0),
                up=c(0, 0, 13, .87, 28, .46, 43, .13, 63, 0), turn=.25+.61*focus,
                lid=c(0, 0, 48, 0, 53, 1, 60, 0),
                chirp=c(0, 0, 22, 0, 31, .71, 36, 0), cap=c(0, 0, 12, 1.15, 24, -1.24, 35, 0))


def _tap(i):
    c = lambda *keys: curve(i, *keys)
    return Bird(x=c(0, 43, 6, 42.3, 17, 41.2, 28, 44.4, 43, 42.2, 59, 43),
                y=c(0, 50, 7, 56.48, 15, 45, 25, 51, 35, 48.41, 44, 51.14, 59, 50),
                press=c(0, 0, 7, .92, 17, -.21, 27, .23, 42, 0),
                tilt=c(0, -3, 7, 1.31, 18, -10, 26, -6.71, 40, 1.26, 59, -3),
                lid=c(0, 0, 4, 1, 12, 1, 18, .11, 26, 1, 35, 1, 42, 0),
                cap=c(0, 0, 7, 2, 18, -1.61, 27, 1.22, 37, 0),
                wave=c(0, 0, 11, 0, 20, .83, 26, .48, 34, 1, 48, 0),
                tail=c(0, 0, 13, 7, 17, -3, 34, -6, 45, 0),
                grin=c(0, .29, 6, 1, 39, 1, 59, .29), chirp=c(0, 0, 7, 0, 14, .96, 25, .46, 34, 1, 47, 0))


def _carry(i):
    t = 2*pi*i/72
    return Bird(y=42+.63*sin(t), tilt=-3+4.16*sin(t), up=-.74, air=11+.8*sin(t),
                tuck=1, flap=.79+.24*sin(3*t), lid=curve(i, 0, 0, 25, 0, 29, 1, 34, 0),
                chirp=.74+.2*sin(2*t), tail=6*sin(t), scarf=-14*sin(t))


def _land(i):
    a = blend(_carry(0), Bird(), min(1, (i/10)**2))
    a.y += curve(i, 0, 0, 9, 0, 14, 6, 21, -2.05, 29, .58, 35, 0)
    a.press = curve(i, 0, 0, 10, 0, 14, .89, 24, -.28, 35, 0)
    a.cap = curve(i, 0, 0, 8, 0, 13, 3, 20, -1.39, 27, .71, 35, 0)
    a.lid = curve(i, 0, 0, 7, 0, 12, 1, 19, 1, 25, 0)
    return a


def _sleep(i):
    t = 2*pi*i/180
    return Bird(y=65-.96*sin(t), tilt=6+.52*sin(t), up=-.57,
                turn=.11, lid=1, grin=0, press=.77, tail=5+1.5*sin(t), cap=1.5+.77*sin(t))


def _doze(i):
    a = blend(Bird(), _sleep(0), ease((i-9)/38))
    a.y += curve(i, 0, 0, 8, -1.32, 17, 2, 27, -1.57, 44, .73, 47, 0)
    a.chirp = curve(i, 0, 0, 12, .96, 22, .74, 32, 0)
    a.lid = curve(i, 0, 0, 12, .73, 21, .13, 31, .93, 37, .6, 43, 1)
    return a


def _wake(i):
    a = blend(_sleep(0), Bird(), ease((i-4)/34))
    a.y += curve(i, 0, 0, 9, 2.1, 30, -4.75, 39, 1.7, 47, 0)
    a.lid = curve(i, 0, 1, 13, .5, 19, 1, 33, .21, 37, 1, 45, 0)
    a.chirp = curve(i, 0, 0, 22, 0, 28, 1, 41, 0)
    a.flap = curve(i, 0, 0, 14, 0, 24, .75, 39, 0)
    return a


def _trick(i):
    c = lambda *keys: curve(i, *keys)
    # Crouch, crease the paper between the two wing tips, launch, then
    # recoil as the glider catches the top of the cap.
    hop = max(0, 1-((i-106)/10)**2)
    a = Bird(x=c(0, 43, 42, 41.64, 65, 43.78, 92, 42, 106, 44, 136, 42, 193, 44.37, 215, 43),
             y=c(0, 50, 26, 55, 42, 48, 68, 47, 80, 51, 96, 54, 105, 47, 118, 53, 146, 50,
                 155, 54.35, 163, 47.01, 176, 53, 187, 47, 205, 51.61, 215, 50)-6.11*hop,
             tilt=c(0, -3, 27, 5, 57, -4, 72, 1, 87, -8, 102, -6, 117, 6, 138, -3, 153, -7, 162, 4, 181, -5, 215, -3),
             turn=c(0, .25, 13, -.2, 63, .35, 85, .74, 103, .79, 132, .27, 165, .46, 215, .25),
             up=c(0, 0, 8, -.82, 61, -.93, 84, -.56, 97, -.25, 108, .32, 123, 1, 180, 1, 198, .64, 215, 0),
             gaze=c(0, .31, 9, -.42, 47, -.16, 76, .26, 93, 1, 122, 1, 134, .35, 145, -.6, 159, .17, 195, .81, 210, .31),
             cap=c(0, 0, 26, 2, 36, -.87, 49, .31, 70, 0, 97, 1.35, 106, -1.56, 119, 1.48, 133, 0, 156, 2.48, 166, -.91, 182, .54, 211, 0),
             lid=c(0, 0, 20, 0, 26, 1, 32, 0, 69, 0, 74, .73, 81, 0, 93, 0, 99, 1, 106, 0, 151, 0, 155, 1, 160, 0, 188, 0, 194, 1, 201, 0),
             grin=c(0, .29, 65, .17, 89, 1, 149, .6, 156, 1, 201, 1, 215, .29),
             chirp=c(0, 0, 38, 0, 43, .66, 49, 0, 88, .11, 104, .83, 115, 1, 143, 0, 159, .74, 170, 0, 184, .81, 203, 0),
             press=c(0, 0, 22, .54, 44, 0, 96, .61, 105, -.28, 118, .97, 131, 0, 153, .76, 163, -.19, 176, .28, 203, 0),
             grip=c(0, 0, 13, 0, 28, 1, 101, 1, 110, 0),
             flap=c(0, 0, 96, 0, 107, 1, 116, .47, 122, .9, 134, 0),
             tail=c(0, 0, 36, -5, 52, 3, 99, -7, 107, 5, 123, -6, 145, 0),
             scarf=c(0, 0, 92, 0, 103, 15, 125, -9, 139, 5, 152, 0), air=6.34*hop, tuck=hop)
    if 12 < i < 204:
        a.sx = c(12, 41, 47, 42, 69, 43, 87, 48, 96, 47, 105, 58, 113, 68, 129, 59, 147, 39, 155, 42, 184, 56)
        a.sy = c(12, 81, 27, 83, 46, 75, 82, 73, 97, 76, 106, 61, 115, 41, 125, 22, 138, 12, 155, 18)
        a.size = c(12, 0, 23, 0, 40, 1.13, 53, 1.13, 69, .93, 100, .93, 112, .89, 128, .71, 145, .75, 170, .78, 180, .65, 197, 0)
        a.fold = c(0, 0, 56, 0, 69, .47, 74, .38, 90, 1)
        a.spin = c(0, 0, 26, -7, 46, 5, 64, -3, 99, -9, 113, -21, 133, 11, 148, 19, 154, 4, 179, -7, 195, -34)
        a.glint = c(0, 0, 85, 0, 91, .71, 96, 0, 176, 0, 188, 1, 203, 0)
        if i >= 146:
            x, y = _socket(a, 1, -29.42+a.cap)
            t = ease((i-146)/7)
            a.sx = mix(a.sx, x, t)
            a.sy = mix(a.sy, y-5.7, t)
            if i > 174:
                t = ease((i-174)/24)
                a.sx += 16*t
                a.sy -= 7.8*t
    return a


_actions = dict(idle=_idle, look=_look, tap=_tap, trick=_trick, carry=_carry,
                land=_land, doze=_doze, sleep=_sleep, wake=_wake)


def shadow(action, n):
    a = _actions[action](n)
    return 82, 46-a.air, .21*min(n/10, 1) if action=='land' else .21-.015*a.air


def pose(action, n):
    return p.render(80, 0, lambda: _draw(_actions[action](n)))


def lift(action, n, k):
    start = _actions[action](n)
    a = blend(start, _carry(0), ease(k/11))
    a.y = mix(start.y, 42, ease(k/10))-.83*sin(pi*k/11)
    a.air = mix(start.air, 11, ease((k-1)/10))
    a.cap -= 1.12*sin(pi*k/11)
    # Keep folding paper at the grip, then stow it before the wings fan out.
    a.sx = start.sx
    a.sy = start.sy-min(4, max(0, start.sy-15))*ease(k/8)
    a.fold = start.fold
    a.spin = start.spin+12*ease(k/8)
    a.size = start.size*(1-ease(k/7))
    a.grip = start.grip*(1-ease(k/7))
    a.glint = start.glint*(1-ease(k/6))
    return p.render(80, 0, lambda: _draw(a))
