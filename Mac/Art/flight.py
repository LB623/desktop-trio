"""Pre-inked flight cels, centred on the same pivot as the hand-held props."""
from archive import res, Bank, dump
import identities, glider, gum, forge
import ink as p
from math import sin,cos,pi

path=res/'Visits'/'air'
bank=Bank(path)
def draw(fn):
    im=p.render(52,-26,lambda:(p.move(0,26),fn(),p.end())).crop((0,0,104,104))
    a,b,c,d=im.getbbox()
    assert min(a,b,104-c,104-d)>0
    return bank.add(im,True)

def bubble(i,k=0):
    gum._bubble(i,(-.91*14,14*(.37+.053*sin((i-69)*.16))),14,k)

def banked(i,a):
    # Project the two folded wings and keel independently. The tip stays
    # on the centreline even when the plane is edge-on to the viewer.
    c=cos(pi*i/16)
    v=sin(pi*i/16)
    def corner(x,y,z=0):
        return (x,y*c+z*v)
    p.move(0,0,a)
    nose=(19,0)
    tail=corner(-17,-12,-2)
    crease=corner(-7,4,4.4)
    wing=corner(-14,10,-3.6)
    keel=corner(-8,12,5)
    p.poly('318ecd',*crease,nose,keel,sw=1.55)
    p.poly('a6e6ff',*tail,nose,crease,sw=1.72)
    p.poly('fffbe8',*corner(-14,-10,-1.7),corner(14,-.7,.24),corner(-8,1,3))
    p.poly('86d7f3',*crease,nose,wing,sw=1.64)
    p.poly('f9fff4',*corner(-6,5,3.4),corner(13,1,.7),corner(-11,8.6,-2))
    p.line('458ac6',1.27,*corner(-9,-7,-.3),corner(-5,-2.2,1))
    p.end()

def trail(which):
    if which=='star':
        forge._glint(0,0,.78)
    elif which=='plane':
        p.box('388dbc',-2,-2,4,4,.55)
        p.box('ecffff',-1.34,-1.34,2.68,2.68,.34)
    else:
        p.oval('77ffb3d9',0,0,3.6,3.6,.99,'cfad3c72')
        p.line('fff6e9',1.2,-2,-1,(-1,-2),(0,-2))
tracks={'plane':[draw(lambda:glider._fold(100,(0,0,i*2))) for i in range(180)],
        'star':[draw(lambda:forge._star(100,False,(0,0,i*2))) for i in range(180)],
        'bubble':[draw(lambda:bubble(90+i)) for i in range(40)],
        'trail':[draw(lambda:trail(k)) for k in ['plane','star','bubble']]}
tracks['roll']=[draw(lambda:banked(i,a*3)) for i in range(1,16) for a in range(120)]
tracks['shine']=[draw(lambda:bubble(90+i/5,(1-cos(pi*i/50))/2)) for i in range(51)]
bank.close()
dump(path/'tracks.json',tracks)
