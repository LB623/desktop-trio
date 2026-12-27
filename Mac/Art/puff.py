"""绵绵，一打喷嚏就寄出云朵的卷角羊。"""
from dataclasses import dataclass
from math import cos, sin, pi, radians
import ink as p
from performance import curve, ease, mix
from post import INK, blend, eye, glint, paper

ID = 'puff'
NAME = '绵绵'
TRICK = '阿嚏！一封云朵信'
RELEASE = 184


@dataclass
class Wool:
    x: float = 39.4
    y: float = 48
    roll: float = -2
    yaw: float = .29
    press: float = 0
    stare: float = .23
    up: float = 0
    blink: float = 0
    smile: float = .2
    gasp: float = 0
    nose: float = 0
    air: float = 0
    loose: float = 0
    reach: float = 0
    bob: float = 0
    ears: float = 0
    tail: float = 0
    breeze: float = 0
    sx: float = 0
    sy: float = 0
    spin: float = 0
    size: float = 0
    fluff: float = 0
    gold: float = 0


def _socket(a, u, v):
    r = radians(a.roll)
    u *= 1+.031*a.press
    v *= 1-.079*a.press
    return a.x+u*cos(r)-v*sin(r), a.y+v*cos(r)+u*sin(r)


def _horn(side):
    p.move(side*23.39, -8.8, 0, side, 1)
    p.oval('b3603a', 0, 0, 9.78, 10.16, 1.93, INK)
    p.oval('ffad34', -.34, -1.38, 8.47, 7.94)
    p.line('ffec89', 2.36, -6.09, -4.54, (-3.38, -10.18, 4.41, -8.6, 6.3, -4.95))
    p.line('97402c', 1.47, -8.67, 3.13, (-3.2, 10.63, 8.1, 6.81, 6.72, -1.4),
           (5.8, -7.87, -4.14, -6.57, -3.9, -.57), (-3.78, 4, 2.63, 3.85, 2.27, .09))
    p.line('ffdf60', 1.5, .08, -2.28, (3.44, -3.27, 4.95, .25, 3.5, 2))
    p.line('883032', 1.3, -4, 4.19, (-4.2, 7.6))
    p.line('883032', 1.27, 7.28, 1.34, (9.45, 2.31))
    p.end()


def _head(a):
    p.move(a.x, a.y, a.roll, 1+.031*a.press, 1-.079*a.press)
    for d in (-1, 1):
        p.move(24*d, -2.51, d*(8+a.ears), d, 1)
        p.poly('ffca98', -4, -2, (6, -7, 14, 4, 9, 6), (4, 9, -3, 6, -4, -2), sw=1.82, edge=INK)
        p.poly('ef8385', -1, -.16, (4, -4, 10, 4, 8, 5), (4, 5, 1, 4, -1, -.16))
        p.end()
    # The outer fleece and the recessed warm face have separate silhouettes.
    p.path('c7c0ef', [-23, -9, (-28, -18, -15, -25, -9, -21),
           (-5, -30, 5, -29, 9, -22), (19, -27, 28, -14, 23, -5),
           (32, .06, 30, 11, 24, 13), (25, 21, 14, 25, 9, 21),
           (3, 27, -4, 27, -10, 22), (-19, 26, -26, 21, -26, 14),
           (-33, 8, -31, -3, -23, -9)], 2.05, INK)
    p.poly('fff8dc', -25, -7, (-25, -22, -11, -21, -8, -17), (-7, -25, 6, -25, 11, -19),
           (19, -22, 25, -14, 23, -6), (30, -.56, 30, 9, 22, 12),
           (23, 20, 13, 22, 8, 17), (3, 23, -5, 23, -10, 19),
           (-17, 23, -24, 17, -23, 12), (-31, 9, -31, -5, -25, -7))
    for d in (-1, 1):
        _horn(d)
    p.move(4*a.yaw, -1.74*a.up)
    p.path('ce7852', [-19, 1, (-17, -14, 17, -15, 20, 0),
           (23, 10, 16, 18, 1, 18), (-13, 19, -23, 13, -19, 1)], 1.36, '57253c')
    p.poly('ffbd79', -18, 5, (-17, -10, -7, -6, 2, -9),
           (14, -12, 21, -2, 19, 7), (16, 20, -18, 21, -18, 5))
    for d in (-1, 1):
        p.oval('f77a69', 13*d+.65, 8.46, 4.42, 2.21)
        p.line('ffb497', 1.08, 12.64*d, 7.15, (12.1*d, 8.61))
        eye(9.41*d+.69, 1.42, a.stare, a.up, a.blink, a.smile, 'a94c41', 'ffb95e')
    p.move(1.81*a.yaw, 8.32-1.28*a.nose)
    p.oval('fff0c6', 0, 1.23, 8.46, 5.29)
    if a.gasp > .04:
        p.oval('673045', 0, 2.3, 3.72*a.gasp, 3.92*a.gasp, .96, INK)
        p.oval('ff7674', 0, 2.36+1.79*a.gasp, 2.77*a.gasp, 1.31*a.gasp)
    p.line('6a2735', 1.26, -3.81, 2.1-1.11*a.smile, (-1.37, 4, 0, 1), (1.47, 4, 3.84, 2.1-1.11*a.smile))
    p.poly('c35152', -2.82, -1.28, (-3, -3, 3, -3, 2.77, -1.28),
           (1.68, .7, -.29, 2.84, -2.82, -1.28), sw=1.17, edge=INK)
    p.box('ffa687', -1.82, -1.91, 1.72, .83)
    p.end()
    p.end()
    p.move(.27, -14+a.bob)
    p.path('e0cff4', [-18, .39, (-20, -6, -13, -10, -9, -8), (-5, -17, 6, -14, 8, -8),
           (16, -11, 22, 3, 16, 6), (12, 9, 6, 7, 5, 5), (1, 12, -6, 10, -9, 6),
           (-14, 9, -19, 4, -18, .39)], 1.49, INK)
    p.poly('fffdf4', -17, 1, (-18, -6, -12, -8, -8, -6), (-4, -17, 6, -12, 7, -6),
           (16, -10, 21, 5, 13, 4), (10, 5, 7, 3, 7, 1), (5, 6, -2, 11, -8, 3), (-11, 6, -16, 4, -17, 1))
    p.line('d79e9a', 1.28, -4, -.47, (-5, -5, 4, -4, 2.2, .72), (1.4, 2.01, -.62, 1.18, -.48, .11))
    p.end()
    p.end()


def _body(a):
    g = 95-a.air
    p.move(40, g)
    p.move(-23, -13, 18*a.tail)
    p.path('fff4d5', [4, 1, (-4, 9, -10, 4, -8, 0), (-14, -5, -5, -12, -2, -7),
           (4, -14, 12, -3, 4, 1)], 1.85, INK)
    p.line('b5a4cc', 1.21, -5, -3, (-.18, -7, 2, -1, -3, -.72))
    p.end()
    for d in (-1, 1):
        p.move(d*(11-1.3*a.loose), -4+d*2*a.loose, d*16*a.loose)
        p.box('f3ad7e', -5, -10, 9.54, 13, 2, 1.6, INK)
        p.box('59324b', -6, -2.52, 12.4, 6.41, 2.55, 1.65, INK)
        p.box('aa6574', -4, -1.34, 5, 1.74)
        p.end()
    p.oval('b9aed9', 0, -21, 22.28, 16.84, 2.11, INK)
    p.oval('fff9df', -.83, -22, 20.58, 15.17)
    p.line('874040', 4.16, -14, -32, (-4, -18, 12, -14))
    p.line('e99841', 1.8, -14, -32, (-4, -18, 12, -14))
    p.move(12.7, -12.1, -6+a.tail*3)
    p.box('b82d4d', -9.6, -5.72, 18.9, 12.72, 2.55, 1.68, INK)
    p.poly('ff6261', -9.22, -4.93, (8.85, -4.94), (3.15, 1.72), (-3, 1.72), sw=1.25, edge='7a2948')
    p.box('ffcb40', -1.85, -.75, 3.92, 3.87, .6, 1.09, '681a36')
    p.end()
    p.move(-15.2, -28, -11*a.breeze)
    p.poly('037d84', 2, 0, (-7, -4, -15, .36, -17, 5), (-11.49, 4.81), (-14.67, 9.8),
           (-5, 9, 0, 6, 2, 0), sw=1.54, edge=INK)
    p.line('3ee9bd', 1.92, -11.4, 2.72, (-8.76, 1.61, -3, 1.47))
    p.end()
    p.box('168c87', -17, -33.8, 33, 13, 5.9, 1.77, INK)
    p.line('61e7bd', 2.59, -13, -26.23, (-6, -21, 6, -24.22, 13, -26))
    p.end()


def _draw(a):
    _body(a)
    _head(a)
    # The forelegs are fixed at the shoulders, not to the bobbing face.
    for d in (-1, 1):
        r = a.reach*(.77 if d < 0 else 1)
        tx = 40+d*(16.23+6*r-5.63*a.loose)
        ty = 78.3-15.5*r-a.air+2*a.loose
        p.line(INK, 10.43, 40+d*18.17, 72-a.air, (40+d*21.6, 75-a.air, tx, ty))
        p.line('ffd098', 7.16, 40+d*18.17, 72-a.air, (40+d*21.6, 75-a.air, tx, ty))
        p.oval('613151', tx, ty, 5.35, 4.37, 1.83, INK)
        p.oval('c07371', tx-1.1, ty-1.53, 2.14, 1.04)
    if a.fluff > .06:
        p.move(a.sx, a.sy, a.spin, a.fluff, a.fluff)
        p.path('f8fcff', [-6, -1, (-7, -4, -3, -5, -2, -3), (-1, -8, 6, -6, 5, -1),
               (10, 1, 6, 6, 3, 4), (-1, 7, -6, 5, -6, 2), (-9, 2, -9, -.24, -6, -1)], 1.25, '563675')
        p.line('aeb9f2', 1.59, -4, 2, (-.74, 5, 2, 2.43, .62, -.42))
        p.end()
    paper(a.sx, a.sy, a.spin, a.size)
    if a.gold > 0:
        glint(a.sx-12.1, a.sy+2.6, a.gold)
        glint(a.sx+10, a.sy-3.56, .69*a.gold)


def _idle(i):
    t = 2*pi*i/180
    c = lambda *keys: curve(i, *keys)
    return Wool(y=48-.95*sin(t), roll=-2+1.1*sin(t), up=c(0, 0, 74, 0, 97, .36, 112, 0),
                ears=c(0, 0, 20, 0, 27, -12, 32, 4, 42, 0, 99, 0, 108, -7, 119, 0),
                stare=c(0, .23, 63, .23, 75, -.7, 97, -.7, 114, .23),
                blink=c(0, 0, 48, 0, 53, 1, 58, 0), bob=.61*sin(2*t),
                tail=c(0, 0, 19, 0, 32, 1, 42, -.56, 53, 0), breeze=sin(t))


def _look(i):
    c = lambda *keys: curve(i, *keys)
    r = c(0, 0, 4, 0, 17, 1, 31, .86, 47, .98, 65, 0)
    return Wool(x=39.4+2.08*r, y=48-2.13*r, roll=-2+5.7*r, stare=.23+c(0, 0, 6, 1, 48, .8, 59, -.4, 69, 0),
                yaw=.29+.55*r, ears=-11*r, up=c(0, 0, 17, .94, 35, .31, 51, .78, 66, 0),
                blink=c(0, 0, 54, 0, 58, 1, 64, 0), bob=c(0, 0, 14, 1.1, 23, -.86, 39, 0))


def _tap(i):
    c = lambda *keys: curve(i, *keys)
    return Wool(y=c(0, 48, 6, 54, 14, 43.1, 21, 49, 32, 47.21, 46, 49.23, 59, 48),
                roll=c(0, -2, 7, 1, 16, -5.6, 29, 4.5, 46, -3.11, 59, -2),
                blink=c(0, 0, 5, 1, 14, .03, 23, 1, 35, 1, 44, 0),
                press=c(0, 0, 6, .83, 15, -.36, 22, .12, 35, 0),
                smile=c(0, .2, 6, 1, 41, 1, 59, .2), gasp=c(0, 0, 7, 0, 18, .84, 34, .31, 46, 0),
                reach=c(0, 0, 7, 0, 19, .86, 25, .63, 32, .92, 46, 0),
                ears=c(0, 0, 6, 7, 14, -13, 23, 9, 32, -5, 50, 0),
                bob=c(0, 0, 8, 2, 17, -1.72, 26, .6, 37, 0))


def _carry(i):
    t = 2*pi*i/72
    return Wool(y=39.7+.47*sin(2*t), roll=-2+2.7*sin(t), up=-.88, gasp=.72+.14*sin(t),
                air=10+.7*sin(2*t), loose=1, reach=.24+.15*sin(t), ears=11*sin(t), breeze=sin(t),
                blink=curve(i, 0, 0, 41, 0, 47, 1, 53, 0))


def _land(i):
    a = blend(_carry(0), Wool(), min(1, (i/10)**2))
    a.y += curve(i, 0, 0, 7, 0, 13, 6, 20, -2.36, 27, .76, 35, 0)
    a.bob = curve(i, 0, 0, 10, -.94, 15, 2.3, 23, -1.1, 35, 0)
    a.press = curve(i, 0, 0, 10, 0, 14, 1, 22, -.23, 35, 0)
    a.blink = curve(i, 0, 0, 8, 0, 12, 1, 17, 1, 24, 0)
    return a


def _sleep(i):
    t = 2*pi*i/180
    return Wool(y=64.34-1.15*sin(t), roll=3.65-.73*sin(t), press=.85, blink=1, smile=0, bob=.39*sin(t), ears=12)


def _doze(i):
    a = blend(Wool(), _sleep(0), ease((i-13)/34))
    a.y += curve(i, 0, 0, 7, 1, 16, -3, 27, 1, 39, -.5, 47, 0)
    a.gasp = curve(i, 0, 0, 12, 1, 19, .91, 30, 0)
    a.blink = curve(i, 0, 0, 11, .43, 18, 0, 26, .82, 33, .37, 43, 1)
    return a


def _wake(i):
    a = blend(_sleep(0), Wool(), ease((i-4)/31))
    a.y += curve(i, 0, 0, 7, 2, 31, -4, 39, 1.39, 47, 0)
    a.blink = curve(i, 0, 1, 9, .47, 15, 1, 24, .16, 29, .7, 35, 0)
    a.ears += curve(i, 0, 0, 18, -11, 24, 8, 35, -4, 46, 0)
    return a


def _trick(i):
    c = lambda *keys: curve(i, *keys)
    # A puff tickles the cheek. The eyes close before the sneeze, and the
    # loose fringe continues past the apex of the jump.
    hop = max(0, 1-((i-89)/10)**2)
    a = Wool(x=c(0, 39.4, 34, 40.2, 52, 38.76, 73, 37.65, 82, 41.28, 100, 39, 133, 40.7, 160, 39, 215, 39.4),
             y=c(0, 48, 19, 46, 43, 48, 52, 49.7, 64, 44, 76, 54, 85, 46, 97, 48, 102, 54, 110, 46,
                 122, 47, 134, 51, 144, 46, 162, 53, 175, 44.7, 187, 49, 215, 48)-7.4*hop,
             roll=c(0, -2, 31, 5, 57, -6, 76, -4, 88, 8, 103, -3, 121, -2, 135, 7, 146, 3, 166, -5, 198, 0, 215, -2),
             press=c(0, 0, 75, .82, 83, -.31, 98, 0, 104, .97, 117, 0, 135, .62, 144, 0, 165, .75, 179, 0),
             blink=c(0, 0, 47, 0, 54, .79, 61, 0, 67, .35, 73, 1, 91, 1, 98, 0, 131, 0, 135, 1, 139, 0, 181, 0, 189, 1, 198, 0),
             nose=c(0, 0, 37, 0, 43, 1, 47, 0, 51, 1, 55, 0, 61, 1, 68, 0),
             stare=c(0, .23, 11, .3, 26, 1, 51, 1, 77, .06, 96, 1, 135, .88, 175, .61, 215, .23),
             up=c(0, 0, 15, 1, 27, .7, 41, -.79, 66, -.81, 79, .23, 101, 1, 173, 1, 196, .41, 215, 0),
             smile=c(0, .2, 60, 0, 105, .3, 145, 1, 197, 1, 215, .2),
             gasp=c(0, 0, 55, 0, 64, .96, 76, .05, 83, 1, 90, .94, 101, 0, 119, .36, 135, .73, 148, 0),
             ears=c(0, 0, 34, -11, 50, 6, 74, 14, 86, -22, 103, 13, 115, -12, 130, 0, 141, 8, 164, -9, 196, 0),
             reach=c(0, 0, 30, 0, 55, .64, 77, 1, 90, .79, 110, 0, 130, .46, 149, .19, 173, .83, 201, 0),
             bob=c(0, 0, 69, 0, 78, 1.75, 89, -1.45, 102, -.5, 106, 2.1, 114, -.75, 132, 0, 142, 1.41, 169, -1, 197, 0),
             air=7.84*hop, loose=hop, breeze=c(0, 0, 68, 0, 85, 1, 108, -.86, 133, 0))
    if not 8 < i < 195:
        return a
    a.fluff = c(8, 0, 18, .63, 33, .87, 47, .64, 76, .61, 84, 1.23, 93, 0)
    a.size = c(0, 0, 83, 0, 93, 1.06, 102, .88, 132, .92, 161, .9, 173, .86, 188, 0)
    a.spin = c(0, 0, 55, 42, 77, -23, 92, -33, 114, 27, 132, 12, 157, 4, 174, -19, 187, -4)
    a.sx = c(8, 47, 24, 66, 37, 67, 49, 59, 66, 56, 77, 52, 86, 65, 99, 64, 132, 65)
    a.sy = c(8, 26, 15, 16, 37, 48, 55, 59, 68, 55, 77, 61, 93, 29, 109, 12, 132, 22)
    a.gold = c(0, 0, 86, 0, 95, .96, 103, 0, 172, 0, 182, 1, 195, 0)
    if i >= 121:
        # The envelope settles on the right horn, rides the recoil, and
        # separates into its own flight when the sheep nods.
        x, y = _socket(a, 24, -18.98)
        t = ease((i-121)/10)
        a.sx = mix(a.sx, x, t)
        a.sy = mix(a.sy, y-c(121, 9.85, 149, 9.85, 156, 9.39, 160, 9.39, 166, 9.96), t)
        if i > 167:
            t = ease((i-167)/24)
            a.sx += t*3
            a.sy -= t*10
    return a


def shadow(action, n):
    a = _actions[action](n)
    return 80, 47-a.air*.96, (0 if action=='carry' else .21-.016*a.air)*min(1, n/10 if action=='land' else 1)


_actions = dict(idle=_idle, look=_look, tap=_tap, trick=_trick, carry=_carry,
                land=_land, doze=_doze, sleep=_sleep, wake=_wake)


def pose(action, n):
    return p.render(80, 0, lambda: _draw(_actions[action](n)))


def lift(action, n, k):
    start = _actions[action](n)
    a = blend(start, _carry(0), ease(k/11))
    a.y = mix(start.y, _carry(0).y, ease(k/10))-.91*sin(pi*k/11)
    a.air = mix(start.air, 10, ease((k-1)/10))
    a.bob += 1.34*sin(pi*k/11)
    a.sx = start.sx
    a.sy = start.sy-min(3, max(0, start.sy-15))*ease(k/8)
    a.spin = start.spin+21*ease(k/9)
    a.size = start.size*(1-ease(k/8))
    a.gold = start.gold*(1-ease(k/7))
    a.fluff = start.fluff*(1-ease(k/7))
    return p.render(80, 0, lambda: _draw(a))
