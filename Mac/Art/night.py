"""Night-shift palette and headlamp for the worker rig."""
import ink, turn

# Reuse the vector paths and vary the paints before rasterization. The
# turned pose interpolates its fabrics between their near and far colors.
paints = {
    # Enamel, trim and the underside of the visor
    'f19911':'099890', 'ffc526':'30e2bb', 'ffe870':'7effd0',
    'ffef99':'b9ffe1', 'ffe993':'b9ffeb', 'fffbe0':'f4ffec',
    'd77611':'086575', 'ffc328':'27ceb4', 'fff195':'bfffe8',
    'd77713':'0a726f', 'e58a10':'148575', 'e88709':'107880',
    'ffbc1d':'28dbbb', 'fff59e':'a8ffdf', 'fffadd':'e2ffef',
    # Cotton undershirt and reflective cuffs
    'e6bc8d':'233057', 'ffedc3':'344576', 'd19869':'20274a',
    'f4d6aa':'2c3960', 'fff0ce':'374d79', 'ffe4bc':'455988',
    'fff9dd':'617ca3', 'deb58b':'458489', 'ffefcd':'9bf5da',
    # Rust-red overalls, knee folds, bib and pocket
    '2f3668':'bb3e2b', '37488a':'ec582d', '232549':'6a2434',
    '242d60':'9a3025', '465da0':'ff9d44', '364279':'d06432',
    '222757':'992938', '394987':'f55023', '242951':'a8312a',
    '47528b':'ff8740', '364581':'ff6a26', '25264e':'8c2d2b',
    '3e4e8e':'ec481d', '283467':'b13e28', '5367ab':'ffda7c',
}


def lamp(yaw):
    # Rotate the lens about the front of the shell. Center it exactly on
    # the mirror axis at the frontal pose so the bezel doesn't change sides.
    ink.move(10.2*yaw, -15.1+1.6*yaw, -7*yaw, 1-.11*yaw, 1)
    ink.box('294565', -8.6, -3.5, 17.2, 7.4, 1.6, 1.55)
    ink.box('8cbfbe', -7.9, -2.85, 15.8, 1.7, .7)
    ink.oval('567590', 0, 0, 6.9, 6.75, 1.7)
    ink.oval('c7e9db', 0, -.8, 5.9, 5.7)
    ink.oval('ff9c28', 0, 0, 4.92, 4.92, 1.41)
    ink.oval('ffe664', 0, -.65, 4.29, 3.91)
    ink.oval('fffcd5', 0, -.57, 3.14, 2.88)
    ink.box('ffffff', -1.5, -3.11, 3, 2.52, .55)
    ink.end()


def night_shift():
    rgba, tint = ink.rgba, turn._tint
    ink.rgba = lambda h: rgba(paints.get(h,h))
    turn._tint = lambda a,b,t: tint(paints.get(a,a), paints.get(b,b), t)
    helmet, cap = ink.helmet, turn._cap

    def side_view(s):
        helmet(s)
        ink.move(-1, -.48+s['helmet'], 2.35+.6*s['turn'])
        lamp(1)
        ink.end()

    def turning_view(p, q, drop):
        cap(p, q, drop)
        p.move(-q, -.48+drop, 2.35*q)
        lamp(q)
        p.end()

    ink.helmet = side_view
    turn._cap = turning_view
