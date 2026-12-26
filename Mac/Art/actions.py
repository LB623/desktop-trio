"""Extend the approved projection with interactive poses. All x/y are in desktop points."""
import json
from copy import deepcopy
from pathlib import Path
from math import radians, cos, sin, pi

base=Path(__file__).resolve().parent
import ink
from performance import curve,ease,mix
import retreat

def joint(b,k,i,x,y):
    b[k][i][0]+=x
    b[k][i][1]+=y

def torso(b,hip,shoulder,head,side=0,carrying=False):
    joint(b,'spine',0,0,hip)
    joint(b,'spine',1,side,shoulder)
    for i in [0,1]:
        joint(b,'head',i,side,head)
    for k in ['near','far']:
        joint(b,k+'Thigh',0,0,hip)
        joint(b,k+'Sleeve',0,side,shoulder)
        joint(b,k+'Sleeve',1,side*.55,shoulder*.75)
        joint(b,k+'Arm',0,side*.55,shoulder*.75)
        if not carrying:
            joint(b,k+'Arm',1,0,hip*.65+shoulder*.16)
            for i in [0,1]:joint(b,k+'Hand',i,0,hip*.65+shoulder*.16)

def idle(source,f,blink=0):
    s,b=deepcopy(source)
    torso(b,0,-.74*f,-1.09*f)
    s.update(blink=blink,pupil=False,brow=.19*f)
    return s,b

def pat(source,i):
    s,b=deepcopy(source)
    def key(*p):return curve(i,*p)
    press=key(0,0,6,1,11,.72,18,-.09,25,.06,32,0)
    droop=key(0,0,5,3.62,10,1.32,15,-1.3,22,.44,29,0)
    s.update(helmet=droop,blink=key(1,0,4,1,10,1,16,0,21,0,26,1,33,1,39,0),
             brow=key(1,0,6,-.72,14,1,32,.53,46,0),
             look=key(0,0,2,-.61,14,-.61,44,0),
             pitch=key(0,-3,9,8,17,-6,26,-1,41,-3),
             smile=key(8,0,23,1,37,.95,50,0))
    torso(b,3.92*press,5.04*press,6.52*press,1.08*press)
    for k in ['near','far']:
        sign=-1 if k=='near' else 1
        for m,j in [('Thigh',1),('Calf',0)]:
            joint(b,k+m,j,sign*3.3*press,-1.28*press)
    return s,b

def heart(i):
    k=curve(i,9,0,17,1.18,22,1,33,.93,46,0)
    if k<=.03:return
    ink.move(84+2*sin(i*.11),curve(i,9,30,23,18,46,11),0,k,k)
    glyph=['.oo...oo.','orrororro','ohrrrrrro','orrrrrrro','.orrrrro.','..orrro..','...oro...','....o....']
    for y,row in enumerate(glyph):
        for x,pixel in enumerate(row):
            if pixel!='.':ink.box({'r':'ff4951','h':'fff0ba','o':ink.INK}[pixel],(x-4)*1.63,(y-4)*1.62,1.72,1.72)
    ink.end()

def supported(source,px=0,breath=0):
    """px is the vertical handle displacement at 2×. Both hands remain attached."""
    s,b=deepcopy(source)
    f=px/28
    torso(b,-7.78*f,-9.73*f+breath*.48,-10.85*f+breath*.71,-1.9*f,True)
    for k in ['near','far']:
        for m,j in [('Thigh',1),('Calf',0)]:
            joint(b,k+m,j,(-6.3 if k=='near' else 1.5)*f,(-.28 if k=='near' else 1.6)*f)
        for m,j in [('Sleeve',1),('Arm',0)]:
            joint(b,k+m,j,1.5*f,-4.93*f)
        for m,j in [('Arm',1),('Hand',0),('Hand',1)]:joint(b,k+m,j,0,-px/2)
    s.update(brow=s['brow']-1.65*f,look=s['look']+.85*f,pitch=s['pitch']+4.5*f+breath*.7,
             mouth=ease((f-.15)/.83),lean=s['lean']-8*f,squat=s['squat']*(1-f))
    return s,b

def actions():
    source=json.loads((base/'bake.json').read_text())
    home=source[0]
    braced=source[312]
    braced[0]['alert']=0
    release,retreating=retreat.clips(source)
    stand=release[-1]
    approach=source[:225]
    brake=[retreat._blend(source[171],stand,ease(i/16)) for i in range(17)]
    # The reaction finishes looking at the second handle. The player supplies the force.
    ready=[]
    for i in range(31):
        s,b=retreat._blend(source[224],braced,curve(i,0,0,5,.07,21,1.04,30,1))
        s.update(look=curve(i,0,.9,4,.81,9,-.34,30,braced[0]['look']),
                 helmet=curve(i,0,s['helmet'],17,-.6,23,.52,30,braced[0]['helmet']),
                 blink=curve(i,0,0,6,1,8,1,12,0),alert=curve(i,11,0,18,1,22,.93,30,0))
        ready.append([s,b])
    return dict(home=[idle(home,i/12) for i in range(-12,13)],
                blink=[idle(home,0,curve(i,0,0,3,1,5,1,10,0)) for i in range(11)],
                pat=[pat(home,i) for i in range(51)],approach=approach,brake=brake,
                ready=ready,hold=[supported(braced,breath=i/10) for i in range(-10,11)],
                lift=[supported(braced,px=i) for i in range(29)],
                release=release,back=retreating,regrip=retreat.regrip(source))

def frame(name,i,clip):
    if name!='pat':return ink.frame(i,clip)
    s,b=clip[i]
    bones={k:(tuple(p[:2]),tuple(q[:2])) for k,(p,q) in b.items()}
    def pose():
        ink.draw_worker(bones,s)
        heart(i)
    return ink.render(128,-12,pose),-24


def props(folder):
    folder.mkdir(exist_ok=True)
    ink.render(132,174,lambda:ink.crate(False)).save(folder/'crate.png')
    ink.render(132,174,lambda:ink.oval('50201831',244,97.8,51.2,2.86)).save(folder/'shade.png')
    def iris():
        ink.oval(ink.INK,2.5,2.5,2.05,2.34)
        ink.box('fffdec',2.38,.64,.9,.91)
    ink.render(5,0,iris).crop((0,0,10,10)).save(folder/'eye.png')
    def up(color):
        ink.poly(color,1,8,(7,.95),(13,8),(9.5,8),(9.5,12.7),(4.5,12.7),(4.5,8),sw=1.75)
        ink.line('fff5ba',1,4,6,(7,3))
    for name,color in [('up','ffbf20'),('caught','3eed9d')]:
        ink.render(14,0,lambda:up(color)).crop((0,0,28,28)).save(folder/(name+'.png'))
    def handle():
        ink.box('ffd32f',1,1,13,6,1,1.2)
        ink.box('fffcbd',2,1.75,10,1.53)
        ink.box('ffaf17',10,.73,3.3,7,1,1.12)
    ink.render(15,0,handle).crop((0,0,30,18)).save(folder/'grip.png')
