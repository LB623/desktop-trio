"""Coffee break. The rim follows the mouth during a sip. A tap offers it to the viewer."""
from math import sin,cos,pi
import receive,forge,pickup,ink as p
from performance import curve,ease,mix
TIMING={'coffee':(229,88,148)}

def pose(key,who,i,boost):
    c=lambda *a:curve(i,*a)
    share=boost and i>88
    lift=c(0,0,13,.1,23,1,29,.82,47,.15,65,.36,88,.22,107,.32,125,.26,143,.56,163,.34,177,.15,205,.86,215,-.04,228,0)
    turn=c(0,0,19,-5,27,-7,42,3,54,-2,76,4,88,2,102,-4,117,10 if share else -8,134,8 if share else -11,146,6 if share else -8,158,8 if share else 3,169,-3,182,4,201,-6,210,-4,219,2,228,0)
    tilt=c(0,-3,11,2,24,9,44,-2,55,5,74,8,88,4,102,-1,119,-7 if share else -14,144,-5 if share else -16,153,-2,162,6,173,-9,190,-3,206,7,220,-5,228,-3)
    dip=3.85*lift+c(95,0,113,-1.4,133,-1,148,.68,162,1.51,172,-.8,185,0)
    s,b=receive._base(turn,dip,tilt,1.45*lift)
    blink=max(receive._pulse(i,t) for t in [23,59,86,111,159,204])
    drink=0 if share else c(93,0,112,1,141,1,154,0)
    s.update(blink=max(blink,drink),look=c(0,0,20,.87,47,.42,72,.62,88,.55,115,-.29,155,-.23,171,-.53,191,.52,221,0),
        alert=c(0,0,19,-9,36,-6,53,-2.7,82,-1.8,88,-1,118,-3 if share else -1,167,-2,196,-5,213,-8,226,0),
        mouth=drink*.51, smile=c(23,0,53,.42,78,.16,88,.21,112,1 if share else 0,144,.97 if share else 0,164,1,190,.67,221,0),
        brow=c(0,0,24,-1,41,1,62,.16,88,.71,111,1.11,137,.6,149,-.3,168,1.27,189,.6,204,-.6,226,0),
        helmet=c(15,0,26,1.14,39,-.45,51,0,114,0,125,-.5,139,.27,149,-1,158,1.38,166,-.85,184,0,208,.77,219,0),
        reachCup=c(9,0,27,.22,49,1,186,1,210,.21,220,0),
        cup=c(22,0,35,1.08,43,1,88,1,117,1.19 if share else 1,162,1.12 if share else 1,180,1,197,.95,211,0),
        angleCup=c(23,-16,42,4,54,-3,81,2,88,1,114,4 if share else -10,143,-2 if share else -24,154,4,163,-6,179,0,210,12))
    u=c(0,14.6,15,8,24,12,42,31,54,35,68,38,88,37,103,31,118,54 if share else 33,145,52 if share else 33,159,47 if share else 35,179,34,195,29,207,10,219,13,228,14.6)
    v=c(0,75.66,20,77,25,76,43,55,57,62,78,59,88,60,98,64,117,48,141,50,150,53,161,59,180,59,192,64,207,77,218,72,228,75.66)
    x,y=receive._head(s,b,12,11)
    u=mix(u,x-17,drink);v=mix(v,y+13,drink)
    h=c(0,0,28,.54,52,.44,84,.21,88,.25,119,.94 if share else .4,144,.8 if share else .45,164,1,191,.31,207,.63,228,0)
    receive._arms(s,b,(.39*(u-14.6),.32*(v-75.66)+dip*.4,u,v,-47*s['reachCup']),
                   (4*h,-4*h,67.4+8*h,76.16-16*h,28*h))
    return s,b

def mug(s,b):
    k=s['cup']
    if k<.04:return
    x,y=b['nearHand'][0]
    p.move(x,y,s['angleCup'],k,k)
    p.box('f9b957',1,-6,13,11,5,1.8)
    p.box('9e4e39',3,-3,7,5,2,1.15)
    p.path('2e8492',[7,-10,(28,-10),(27,4,25,7,21,8),(14,8),(8,7,7,4,7,-10)],1.8)
    p.box('6bdbca',9,-7,14,11,2)
    p.box('b2ffdb',11,-6,2,7,1)
    p.oval('ffefbc',17.4,-9,10.8,3.86,1.66)
    p.oval('793338',17.4,-8.6,8.7,2.28)
    p.line('edad70',1.1,13,-9,(15,-10,19,-9))
    p.poly('ffdf7f',15,-3,(20,-4),(18,-1),(21,-1),(16,5),(17,1),(14,1),sw=.78)
    p.end()
def arm(s,b):
    k=s['reachCup']
    if k<=0:return
    x,y=b['nearHand'][0];u,v=b['nearArm'][0]
    p.ctx.saveLayerAlpha(None,round(255*k))
    for c,w in [(p.INK,14),('c56240',11.3),('ffb56c',9)]:
        p.line(c,w,u,v,(x,y))
    p.oval('df754b',x,y,7.6,7.6,1.51)
    p.oval('ffc07e',x,y-1,6.5,6)
    for n in range(3):
        p.box('ffbb71',x-1,y-4+n*3.5,7.8-n*.5,4,2,1.03,'963d32')
    p.oval('ffce8e',x+1,y-5,4.7,3,1.32)
    p.ctx.restore()
def mist(s,b,i,share):
    x,y=b['nearHand'][0]
    k=curve(i,39,0,54,1,78,1,97,0,158,0,174,.8,197,0)
    if k>0:
        for j in range(2):
            h=sin(i*.17+j*2)
            p.move(x+14+j*6,y-13,0,k,k)
            p.line('98ffffec',2,0,0,(7*h,-7,-7*h,-10,2*h,-15-j*2))
            p.end()
    if share:
        k=curve(i,111,0,122,1.2,129,.9,141,1,162,0)
        if k>0:
            p.move(x+14+sin(i*.14)*3,y-21-(i-111)*.61,-10*sin(i*.19),k,k)
            p.path('ff567d',[0,-4,(-7,-12,-15,-1,0,8),(15,-1,7,-12,0,-4)],1.57)
            p.line('fff1cc',1.9,-5,0,(-6,-2,-4,-3))
            p.end()
    else:
        for j,(u,v) in enumerate([(74,8),(40,-8),(10,11)]):
            forge._glint(u,v,receive._pulse(i,168+j*6,8,14)*1.21)
def layers(key,who,i,boost,s,b,add,hold=False):
    if not hold:add('prop_shadow',1,lambda:forge._shadow(b))
    add(who,3,lambda:pickup.draw(p,b,s),-1)
    if not hold:
        add('prop_mug',5,lambda:mug(s,b))
        if i>=39:add('fx_steam',8,lambda:mist(s,b,i,boost),-28)
    if s.get('reachCup',0)>0:add(who+'_hand',6,lambda:arm(s,b),-1)
