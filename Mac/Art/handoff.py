"""Interpolate skeletons into pickup, never cross-fade full body textures."""
import sys
from archive import res,Bank,dump
import identities, cards, pickup, forge, gum, glider
import ink
from performance import ease,mix

def pose(who,i,boost):
    if who=='dali': return forge._actor(i,boost)
    if who=='aliu': return gum._pose(i,boost)[:2]
    s,b=glider._pose(i,boost)
    glider._arms(i,boost,s,b,glider._plane(i,boost,s,b))
    return s,b

def transition(origin,target,n):
    start,joints=origin
    end,goal=target
    u=ease(n/9)
    s={k:mix(start.get(k,0),end.get(k,0),u) for k in start.keys()|end.keys()}
    # Match the usual independent shadow, outside the clickable body.
    s.update(shade=0,angle=start.get('angle',0))
    b={k:[tuple(mix(a,z,u) for a,z in zip(point[:2],dest[:2]))
          for point,dest in zip(parts,goal[k])] for k,parts in joints.items()}
    return s,b

def render(bank,name,z,draw):
    def paint():
        ink.move(0,1)
        draw()
        ink.end()
    im=ink.render(140,-24,paint)
    rect=im.getbbox()
    if not rect:return
    l,t,r,d=rect
    assert 0<l and r<272 and 0<t and d<204,(name,rect)
    return dict(name=name,id=bank.add(im.crop(rect),True),x=l-48,y=t-2,z=z)

def signature(s,b):
    return [v for k in ('head','nearArm','nearHand','farArm','farHand','spine') for v in b[k][0]] + [
        s['pitch']*.48,s['lean']*.35,s['blink']*6,s['brow']*2,s['look']*4,s['alert']*.6,s['mouth']*4]

def pack(skin):
    who='dali' if skin=='night' else skin
    identities.install(who)
    if skin=='night':identities.night.night_shift()
    art={'dali':forge,'aliu':gum,'laojiao':glider}[who]
    path=res/'Toys'/skin/'Pickup'
    bank=Bank(path)
    targets=pickup.clips(cards.home)['pickup']
    tracks={}
    last={}
    for boost,key in [(False,'ordinary'),(True,'encore')]:
        rows=tracks[key]=[]
        for i in range(art.LENGTH):
            if boost and i<=art.BRANCH:
                rows.append(tracks['ordinary'][i])
                continue
            origin=pose(who,i,boost)
            steps=[]
            def hands(b):
                return [round(2*a) for k in ('nearHand','farHand') for a in b[k][0]]
            for n in range(1,9):
                s,b=transition(origin,targets[n],n)
                sig=signature(s,b)
                # Reuse the last drawing only while the principal joints and
                # facial features are still within one Retina point of it.
                if n not in last or any(abs(v-w)>.82 for v,w in zip(sig,last[n][0])):
                    body=render(bank,who,3,lambda:pickup.draw(ink,b,s))
                    assert body
                    last[n]=(sig,body)
                layers=[last[n][1]]
                if who=='dali':
                    s['tool']=origin[0]['tool']*ease(1-n/7)
                    if s['tool']:
                        grip=render(bank,'dali_grip',7,lambda:forge._fingers(s,b))
                        if grip:layers.append(grip)
                    if 118<i<216 and n<7:
                        def palm():
                            ink.ctx.saveLayerAlpha(None,round(255*ease(1-n/7)))
                            forge._palm(s,b,i)
                            ink.ctx.restore()
                        hand=render(bank,'dali_palm',8,palm)
                        if hand:layers.append(hand)
                steps.append(dict(parts=layers,hands=hands(b)))
            rows.append(dict(start=hands(origin[1]),steps=steps))
    bank.close()
    dump(path/'tracks.json',tracks)

if __name__=='__main__': pack(sys.argv[1])
