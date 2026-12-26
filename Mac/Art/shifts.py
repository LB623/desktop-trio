"""Night clothes for the blue- and red-helmeted workers.

Only a garment's painter sees these inks. Props, gloved fingers and faces
outside it still use the actor's original palette.
"""
import ink as p
import turn


INDIGO = {
    # Cobalt enamel, raised rib and ice-blue reflective brim.
    'f19911':'252685', 'ffc526':'384cd0', 'ffe870':'627df9',
    'ffef99':'accaef', 'ffe993':'a5d5ff', 'fffbe0':'efffff',
    'd77611':'1e2069', 'ffc328':'455ddb', 'fff195':'83beff',
    'd77713':'182275', 'e58a10':'222887', 'e88709':'201e73',
    'ffbc1d':'3e70e7', 'fff59e':'68e9ff', 'fffadd':'d0fbff',
    # Sleeves and reflective cuffs.
    'd19869':'245593', 'f4d6aa':'4785b5', 'fff0ce':'71bfea',
    'ffe4bc':'92d2f5', 'fff9dd':'dbffff', 'deb58b':'48548c',
    'ffefcd':'b4f7ff',
    # Quilted yellow gilet, orange patch pockets and a pencil.
    '314267':'24325e', '55749b':'6bb8ed', '334673':'28234e',
    '496797':'40367a', '28364b':'29346a', '92aac3':'c4f6ff',
    '405a84':'cf6c1d', '6488ad':'ffcc3c', '39577c':'f39422',
    'c0d5db':'fff4a6', 'e66241':'54449e',
    # Indigo trousers.
    '2f3668':'30285d', '37488a':'473c89', '232549':'211e47',
    '242d60':'302863', '465da0':'8366cf', '364279':'5c50a0',
}

EMBER = {
    # Lacquered oxblood shell with hot copper reflections.
    'f19911':'8d163f', 'ffc526':'d72143', 'ffe870':'ff5361',
    'ffef99':'ff9988', 'ffe993':'ffaf84', 'fffbe0':'ffe6b5',
    'd77611':'7b173a', 'ffc328':'f52c43', 'fff195':'ff7848',
    'd77713':'7e1638', 'e58a10':'9c183d', 'e88709':'851936',
    'ffbc1d':'e9273a', 'fff59e':'ff9060', 'fffadd':'ffde94',
    # Petrol shirt and reflective cuffs.
    'd19869':'1c3449', 'f4d6aa':'2f5562', 'fff0ce':'397982',
    'ffe4bc':'47838b', 'fff9dd':'67b2aa', 'deb58b':'246068',
    'ffefcd':'96ecd0',
    # Red vest with a luminous yellow safety stripe.
    'bd662f':'1b3345', 'ffefd2':'37747b', '202e5a':'19233a',
    '32518d':'304556', 'fceacc':'1d4353', 'ffedbf':'69b5ae',
    'de551b':'9f173d', 'ff831a':'eb3342', 'fff0c9':'fff282',
    'ffc348':'ff8850',
    # Charcoal trouser folds.
    '2f3668':'263647', '37488a':'304957', '232549':'182137',
    '242d60':'1e2f42', '465da0':'567b86', '364279':'425a68',
}


def _moon():
    # The little spark sits in the hollow of the crescent.
    p.path('ef9024',[-5.5,-2.4,(-4.3,2.6,4.2,3.2,5.4,-2.4),
                      (6.7,7.1,-6.6,7.1,-5.5,-2.4)],1.48)
    p.poly('fff183',-5,-1.2,(-3,3.3,3,3.3,5,-1.2),(4,5.4,-4,5.4,-5,-1.2))
    p.poly('fff9c2',0,-6.1,(1.1,-3.6),(3.6,-2.6),(1,-1.6),(0,.47),
           (-1,-1.6),(-3.6,-2.6),(-1.1,-3.6),sw=1.01)


def _flame():
    p.path('ff7d1b',[0,5,(-5.5,4.85,-6.55,.14,-4,-2.95),
                      (-3.95,-.89,-2.81,-.12,-2.66,-.85),
                      (-3.18,-4.1,.54,-4.66,-.3,-6.64),
                      (2.06,-5.45,3.11,-2.45,2.97,-.83),
                      (3.94,-1,4.23,-2.51,4.19,-2.85),
                      (6.47,.24,5.54,4.91,0,5)],1.45)
    p.poly('fff052',0,4.49,(-5,4,-3.7,.56,-1.8,-.49),
           (-2,1.55,-.74,.91,-.33,-2.97),(1.88,-1.43,4.3,4.01,0,4.49))
    p.poly('fffdd0',0,4.29,(-1.9,4.3,-1.21,2,.08,.93),(1.16,2.41,2,4,0,4.29))


def install(who):
    palette,emblem=(INDIGO,_moon) if who=='aliu' else (EMBER,_flame)
    rgba,tint=p.rgba,turn._tint
    def dyed(draw):
        def paint(*args):
            p.rgba=lambda h:rgba(palette.get(h,h))
            turn._tint=lambda a,b,t:tint(palette.get(a,a),palette.get(b,b),t)
            try:
                draw(*args)
            finally:
                p.rgba,turn._tint=rgba,tint
        return paint

    p.arm,p.body,p.leg=map(dyed,(p.arm,p.body,p.leg))
    turn._arm,turn._body,turn._leg=map(dyed,(turn._arm,turn._body,turn._leg))
    helmet,cap=dyed(p.helmet),dyed(turn._cap)

    def badge(yaw):
        p.move(7.65*yaw,-15.95+.67*yaw,-7*yaw,1-.085*yaw,1)
        emblem()
        p.end()

    def profile(s):
        helmet(s)
        p.move(-1,-.48+s['helmet'],2.35+.6*s['turn'])
        badge(1)
        p.end()

    def turning(ink,q,drop):
        cap(ink,q,drop)
        p.move(-q,-.48+drop,2.35*q)
        badge(q)
        p.end()

    p.helmet,turn._cap=profile,turning
