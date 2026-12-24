"""Dali takes the very same glider off his hardhat and fires it back."""
import json
from math import sin,pi
import sys

import receive
from archive import res,Bank,dump
import cards, forge, glider, handoff, identities, pickup
import ink as p
from performance import curve, ease, mix

TAKE=104
RELEASE=174
LENGTH=240
SOCKET=dict(cue=RELEASE,x=88,y=19,angle=-50,scale=1)


def pose(i):
    if i<=TAKE or i==LENGTH-1:
        return receive._dali(i if i<=TAKE else 0)
    # Eyes find Lao Jiao first. Dropping the shoulders under the little
    # flip leaves the throwing arm enough room to wind up below his chin.
    c=lambda *v:curve(i,*v)
    lean=c(102,2.24,104,3.56,109,6.8,117,1.7,125,7,133,-3,139,-5.7,149,1.5,
           160,-12.8,164,-10.4,174,13,177,15.2,185,4.6,197,8,209,3.4,219,-2.1,230,.83,239,0)
    dip=c(101,2.4,104,2.78,108,4.2,116,.25,126,3.1,131,-.8,139,.71,147,.4,
          151,2.57,161,5.5,170,-.37,174,.76,180,4.5,190,.15,198,1.82,207,.17,
          217,3.03,225,-.4,233,.58,239,0)
    pitch=c(102,1.49,104,2.8,109,6.4,117,-4,124,6,131,-3,138,-10,150,3.2,
            161,10,168,-4,175,-10.4,180,-3,192,-13,204,-6.3,217,6.7,227,-6,239,-3)
    s,b=receive._base(lean,dip,pitch,c(104,.32,116,.1,124,2.3,136,1.23,149,.98,161,2.9,
                                         174,1.41,182,.7,199,.14,216,2.14,227,0))
    # The chin tucks toward the rear shoulder to clear the throwing hand.
    tuck=c(117,0,127,3,137,2,147,6,160,2,166,5,173,12.7,180,3.5,188,0)
    b['head']=[(x-tuck,y) for x,y in b['head']]
    s.update(look=c(104,.6,111,.85,116,.13,127,.32,135,.14,141,.11,149,.64,
                    154,.39,164,.41,174,.07,192,-.21,207,.09,218,.22,230,-.12,239,0),
             alert=c(104,-.39,112,-.61,117,-.23,127,-1.45,136,-.81,148,-.43,156,-1,
                     174,-1.02,183,-1.39,193,-.41,211,.06,221,-.37,239,0),
             brow=c(104,.95,110,.64,116,.13,122,-1.11,128,-.76,137,-.35,150,-.64,
                    161,-1.21,172,-.76,183,-.37,193,.32,202,-.22,215,-1.01,229,.44,239,0),
             blink=max(receive._pulse(i,t) for t in (106,121,150,181,222)),
             helmet=c(104,.14,108,1.22,113,-.66,118,.14,124,1.4,131,-.87,139,.44,144,0,
                      151,1.35,155,-.51,162,1.15,169,-1.5,177,.43,181,1.66,187,-.7,
                      199,0,217,.92,224,-.52,234,0),
             smile=c(104,.22,110,0,200,0,207,.76,215,0),cross=0,
             mouth=c(116,0,123,.87,132,.5,141,.21,152,.72,161,1,165,.61,171,0),
             heat=c(114,0,124,.91,142,.66,162,1,174,.85,186,.43,201,0),
             palm=c(104,1,188,1,193,0),curl=c(181,0,191,1),pin=c(148,0,154,1,169,1,173,0))
    # The balancing fist moves opposite the launch. Boots stay fixed.
    fist=c(104,.395,112,.36,123,.95,138,.78,149,.84,161,1,175,.96,185,.6,207,.36,217,.69,235,0)
    nx=c(104,12.2,111,14.2,125,23,138,18,150,25,162,28,177,4.6,186,8,198,11,
         217,19,226,12.8,239,14.6)
    ny=c(104,73.1,111,74,126,62,137,65,148,67,163,60,175,59,182,71,193,66,
         208,72,217,66,227,74,239,75.66)
    x=c(104,81,109,80,118,81.2,125,78,131,82,138,79,144,80,148,82,
        153,75,161,53,164,53.7,170,71,174,81,177,85,185,78,197,74,211,66,219,63,229,69,239,67.4)
    y=c(102,54.7,104,55.98,108,63,116,59.5,126,65,130,53,134,49,142,65,
        148,62,151,68,161,79,164,77,170,49,174,37,180,42,190,63,202,68,
        217,76,224,73,239,76.16)
    ex=c(104,7.27,109,7.02,118,7.63,126,6.9,134,3.68,143,4.08,150,8.3,162,-2.1,
         168,2.2,174,6.7,181,9.74,193,5,210,2.2,220,-1.34,239,0)
    ey=c(104,-3.18,109,1.1,118,-.22,126,1.8,134,-7.3,144,-5,151,1.8,162,3.19,170,-3.6,
         176,-12,182,-7,191,.8,201,-1.88,217,1.36,239,0)
    receive._arms(s,b,(-5*fist+.36*(nx-12.2),-4.2*fist+.6*dip+.31*(ny-73.1),nx,ny,-31*fist),
                  (ex,ey,x,y,11*fist))
    return s,b


def plane(i,s,b):
    if i<=TAKE:return receive._plane(i,s,b)[:3]
    c=lambda *v:curve(i,*v)
    # Flip the paper over his open palm before catching the central fold.
    # The wrist follows through for three frames after it leaves the fingers.
    a=c(101,175,104,168,109,151,116,170,124,165,129,179,
        136,239,143,304,148,351,152,368,157,354,162,366,172,313,174,310,184,301)
    x,y=b['farHand'][0]
    if i<129:return x,y-11.4,a
    if i<148:
        t=(i-129)/19
        u,v=pose(129)[1]['farHand'][0]
        return mix(u,82,t)+8.6*sin(t*pi),mix(v,62,t)-11.4-4*32*t*(1-t),a
    if i<=168:
        dx,dy=glider._roll(5.8,-8.67,a)
        return x+dx*s['pin'],y-mix(11.4,-dy,s['pin']),a
    # The wing accelerates out of the palm and aligns with the first
    # airborne sample. Keep this cubic anchored to the actual grip.
    x,y,_=plane(168,*pose(168))
    t=(i-168)/(RELEASE-168)
    u=1-t
    def out(start,lead,brake,end):
        return u**3*start+3*u*u*t*lead+3*u*t*t*brake+t**3*end
    return out(x,x+5.2,82.7,SOCKET['x']),out(y,y-12.2,25.4,SOCKET['y']),a


def body(s,b):
    receive._body('dali',s,b)
    heat=s.get('heat',0)
    if heat<=0:return
    # The ember colours stay below the eyes and the line of the mouth.
    p.move(*b['head'][0],s['pitch'])
    p.ctx.saveLayerAlpha(None,round(255*heat))
    for x,y,w in ((-4,11,8.4),(26,8.9,4.7)):
        p.oval('58f04c30',x,y,w,4.1)
        p.oval('84f6452a',x,y,w*.76,2.81)
        for j in (-1,0,1):
            p.line('efa73829',1.01,x+j*w*.45-1,y+1.21,(x+j*w*.45+1,y-1.43))
    p.ctx.restore()
    # The lowered brow covers the original glint. Keep the catchlight
    # just below it so the target of his glare remains unmistakable.
    f=heat*ease(1-s['blink'])
    if f>.02:
        x=4.25-1.03*s['look']+.64*s['alert']+1.25*s['turn']
        y=1.36+(-.72+3.26*s['look'])*(1-.91*s['blink'])
        p.box('fffdf0',x-.8*f,y-.57*f,1.44*f,1.36*f)
    p.end()


def palm(s,b):
    # Close the hand as his forearm returns to his side.
    f=s.get('curl',0)
    if f<=0:
        receive._overlay('dali',s,b)
        return
    x,y=b['farHand'][0]
    p.move(x,y,.8*f,1-.37*f,1)
    p.move(-x,-y)
    receive._overlay('dali',s,b)
    p.end()
    p.end()


def thumb(s,b):
    # Close around the near edge of the keel. Separate it from the palm so
    # the fold is visibly between the fingers until the last two frames.
    f=s['pin']
    p.move(*b['farHand'][0],-9+4*f)
    p.ctx.saveLayerAlpha(None,round(255*ease(f*2)))
    p.path('cf613b',[-7,0,(-11,-5,-9,-12*f,-5,-12*f),
                     (-2,-12*f,.4,-10*f,-1,-7*f),(-3,-3*f),(-1,.52,-4,2,-7,0)],1.45)
    p.path('ffae64',[-6,-1,(-9,-5,-9,-10*f,-5,-11*f),
                     (-2,-11*f,-1,-9*f,-2,-7*f),(-4,-2*f),(-4,1,-5,1,-6,-1)])
    p.line('ffde9c',1.61,-6.72,-8.86*f,(-4.57,-10.22*f,-3.28,-8.87*f))
    p.ctx.restore()
    p.end()


def anger(i,s,b):
    # A four-way comic stress mark expands twice with his clenched teeth.
    f=curve(i,115,0,124,1.16,130,.86,140,.91,152,.73,161,1.24,167,.91,177,0)
    if f:
        x,y=receive._head(s,b,-23,-23+s['helmet']*.56)
        p.move(x,y,-18+s['pitch']*.65,f,f)
        for col,w in ((p.INK,5.4),('ff472d',3.15),('ffde7e',.69)):
            for j in range(4):
                p.move(0,0,j*90)
                p.line(col,w,2.71,-8.9,(2.97,-3.51,4.23,-2.21,8.67,-2.48))
                p.end()
        p.end()
    # The steam is free once it escapes. It does not turn with the face.
    for n,start in enumerate((120,129,155,164)):
        t=(i-start)/22
        if not 0<t<1:continue
        a,j=pose(start)
        x,y=receive._head(a,j,-27,9)
        f=ease(t*5)*(1-ease((t-.66)/.34))*(1.21 if n%2==0 else .78)
        p.move(x-min(24,x+10)*(1-(1-t)**3),y-28*t*t-8*t,-12-26*t,f,f)
        p.path('aee1fa',[-7,-1,(-9,-5,-4,-9,-1,-6),(3,-10,7,-7,7,-3),
                         (12,-1,9,4,6,4),(4,8,0,8,-2,6),(-7,8,-12,3,-7,-1)],1.22,'324967')
        p.path('fffbe0',[-7,1,(-9,-3,-4,-9,-1,-4),(2,-9,7,-6,6,-3),
                         (10,-3,9,3,6,3),(4,2,1,4,-2,2),(-5,4,-9,3,-7,1)])
        p.end()
        if t<.6:p.oval('f2fcff',x-13*t,y-7*t,2.44*f,2.1*f,1.04,'355373')


def layers(i):
    if i<=TAKE:return receive.layers('dali',i)
    out={}
    s,b=pose(i)
    def add(name,z,fn,top=-1):
        def paint():
            p.move(0,-top)
            fn()
            p.end()
        im=p.render(140,-24,paint)
        box=im.getbbox()
        if not box:return
        l,t,r,d=box
        assert l>0 and t>0 and r<272 and d<204,(name,i,box)
        out[name]=im.crop(box),l/2-24,t/2+top,z
    add('prop_daliShadow',1,lambda:forge._shadow(b),0)
    add('dali',3,lambda:body(s,b))
    if i<RELEASE:
        add('prop_glider',7,lambda:glider._fold(100,plane(i,s,b)),-10)
    if s['palm']>0:add('dali_hand',6,lambda:palm(s,b))
    if s.get('pin',0)>0:add('dali_thumb',8,lambda:thumb(s,b))
    if 115<i<186:add('fx_steam',9,lambda:anger(i,s,b),-29)
    return out


def pack(skin):
    identities.install('dali')
    if skin=='night':identities.night.night_shift()
    folder=res/'Visits'/skin/'reply'
    bank=Bank(folder)
    poses=Bank(folder/'Pickup')
    targets=pickup.clips(cards.home)['pickup']
    frames=[]
    lifts=[]
    prefix=json.loads((folder.parent/'catch'/'tracks.json').read_text())['ordinary']
    for i in range(LENGTH):
        parts=[]
        for name,(im,x,y,z) in layers(i).items():
            assert x>-24 and x+im.width/2<112 and y>-64 and y+im.height/2<=101
            parts.append(dict(name=name,id=bank.add(im,True),x=round(2*x),y=round(2*y),z=z))
        assert ('prop_glider' in {k['name'] for k in parts})==(receive.CUE<=i<RELEASE)
        if i<=TAKE:assert parts==prefix[i],(skin,i,parts)
        frames.append(parts)
        start=pose(i)
        steps=[]
        for n in range(1,9):
            s,b=handoff.transition(start,targets[n],n)
            main=handoff.render(poses,'dali',3,lambda:body(s,b))
            assert main
            bones=[main]
            if s['palm']>0:
                hand=handoff.render(poses,'dali_hand',6,lambda:palm(s,b))
                if hand:bones.append(hand)
            if s.get('pin',0)>0:
                grip=handoff.render(poses,'dali_thumb',8,lambda:thumb(s,b))
                if grip:bones.append(grip)
            steps.append(dict(parts=bones,hands=receive._hands(b)))
        lifts.append(dict(start=receive._hands(start[1]),steps=steps))
    bank.close()
    poses.close()
    assert frames[0]==frames[-1]
    dump(folder/'tracks.json',dict(ordinary=frames,encore=frames))
    dump(folder/'Pickup'/'tracks.json',dict(ordinary=lifts,encore=lifts))
    dump(folder/'timing.json',dict(branch=TAKE-1,peak=RELEASE))
    x,y,a=plane(RELEASE,*pose(RELEASE))
    assert (x,y,a-360)==(SOCKET['x'],SOCKET['y'],SOCKET['angle'])
    dump(folder/'socket.json',SOCKET)


if __name__=='__main__':
    for skin in sys.argv[1:] or ['dali','night']:pack(skin)
