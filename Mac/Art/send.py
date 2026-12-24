"""Send a toy to another desktop actor. Coordinates use local, right-facing
points. The courier draws the prop starting at cue, never the sender."""
import json
from math import cos,pi,radians,sin
import sys

import handoff, cards, carry, forge, glider, gum, identities, ink, pickup, tap, thumb
from archive import Bank, dump, res
from performance import curve, ease, mix

CLIPS={'laojiao':(glider,88,186),'aliu':(gum,90,190),'dali':(forge,121,224)}

def socket(who,i):
    angle,scale=0,1
    if who=='laojiao':
        x,y,angle=glider._plane(i,False,None,None)
    elif who=='aliu':
        lip,_,_,_,r=gum._pose(i,False)[2:]
        x=lip[0]+.91*r
        y=lip[1]-r*(.37+.053*sin((i-69)*.16))
    else:
        x,y,angle,scale,sy=forge._flight(i,False,forge._actor(i,False)[1])
        assert abs(sy-scale)<.001
    return dict(cue=i,x=x,y=y,angle=angle,scale=scale)

def join(a,b,f):
    # Interpolate individual joints and expression controls, with no image blend.
    s,p=a
    t,q=b
    return ({k:mix(s.get(k,0),t.get(k,0),f) for k in s.keys()|t.keys()},
            {k:[tuple(mix(x,y,f) for x,y in zip(m[:2],n[:2])) for m,n in zip(v,q[k])]
             for k,v in p.items()})

def lookout(i):
    # His throwing hand keeps its follow-through. The other hand rises to
    # his visor while he squints along the trajectory, then he gives a nod.
    s,b=handoff.pose('laojiao',i,False)
    if i<94:return s,b
    c=lambda *v:curve(i,*v)
    j=c(91,0,99,8,115,27,140,65,151,80,170,98,185,114)
    h,k=carry._gesture(j,True)
    h.update(look=c(94,-.6,110,-.47,133,-.18,141,-.27,155,.27,167,.02,185,0),
             alert=c(93,-1.4,116,-.7,144,-.4,157,-1.3,181,0),
             blink=c(100,0,104,1,109,0,120,.15,136,.21,148,.12,154,1,159,0,174,0),
             brow=c(94,.73,106,1,119,-.42,139,-.27,152,.84,164,.77,185,0),
             smile=c(137,0,155,.84,168,.6,185,0),cross=0)
    return join((s,b),(h,k),ease((i-94)/15))

def chuckle(i):
    # Breath escapes in a short recoil. Two unequal shoulder pops travel
    # through the wrist braced against his cheek. The boots stay planted.
    c=lambda *v:curve(i,*v)
    breath=c(90,0,97,-1,111,.73,119,.3,130,1,138,.42,146,.77,157,.21,173,-.13,189,0)
    dip=c(90,0,97,-.79,109,1.6,119,.82,129,3.61,136,-.41,145,2.7,151,.03,164,.91,176,-.41,189,0)
    reach=c(105,0,113,.22,124,1,149,1,163,.22,171,0)
    pitch=c(90,-4,102,-9.4,114,-3.65,121,-6,130,6.84,137,-4.63,145,5.49,154,-3.7,165,1.3,178,-4.1,189,-3)
    s,b=tap._stance(cards.home,-1.1*breath,dip,6.77*breath,1.82*reach,4.9*breath,1.18*dip,pitch)
    s.update(look=c(90,.57,100,-.29,118,-.2,135,.31,154,.09,164,-.12,189,0),
             alert=c(90,0,104,-.81,128,0,151,-.36,165,-.79,189,0),
             blink=c(91,0,96,.89,100,0,116,.08,127,1,132,1,138,.62,143,1,148,1,156,.07,170,0),
             helmet=c(91,0,98,-.68,108,.4,123,0,132,1.15,138,-.7,147,.86,154,-.45,162,.22,172,0),
             smile=c(94,0,109,.63,121,.88,145,.95,164,.76,189,0),
             brow=c(90,.32,98,.98,112,.58,127,.9,133,.63,143,1.06,164,.71,189,0),
             surprise=c(96,0,99,.4,106,0,121,0,128,.46,136,.12,144,.33,152,0),
             over=c(108,0,118,1,154,1,167,0),watch=0,openHand=c(110,0,123,.79,152,.77,163,0))
    hx,hy=b['head'][0]
    a=radians(pitch)
    x=hx+6.1*cos(a)-18.86*sin(a)
    y=hy+6.1*sin(a)+18.86*cos(a)
    tap._arm(s,b,'near',14.19*reach+breath*1.4,-4.36*reach+dip,
             (x-14.6)*reach-1.7*sin(pi*reach),(y-75.66)*reach+3.52*sin(pi*reach),-73*reach)
    tap._arm(s,b,'far',1.82*breath,dip-1.46*reach,1.83*breath,
             dip-.88*breath-3.52*reach,11*reach)
    return join(gum._pose(i,False)[:2],(s,b),ease((i-90)/9))

def approval(i):
    # Keep the hammer side and both boots on the existing forging rig.
    # Only the far arm goes from the cleared anvil to the thumbs-up.
    s,b=forge._actor(i,False)
    c=lambda *v:curve(i,*v)
    j=c(121,0,133,13,145,24,173,54,186,67,195,74)
    f=c(121,0,137,1,173,1,190,0)
    high,k=thumb._pose(cards.home,j)
    for bone in ('farSleeve','farArm','farHand'):
        b[bone]=[tuple(mix(x,y,f) for x,y in zip(m,n)) for m,n in zip(b[bone],k[bone])]
    s.update(twist=mix(s['sway']*5,high.get('twist',0),f),
             thumb=high.get('thumb',0)*f,flash=high.get('flash',0)*f,
             look=mix(s['look'],c(123,-.27,141,-.25,161,.12,173,.04,186,.56),c(121,0,136,1,174,1,187,0)),
             smile=mix(s['smile'],high.get('smile',0),f))
    return s,b

def add(out,key,z,draw,top=0,opacity=1):
    def local():
        ink.move(-40,0)
        draw()
        ink.end()
    gum._add(out,key,40,z,local,top=top,width=144,visible=opacity)

def follow(who,i):
    if who=='dali':
        s,b=approval(i)
        # Retain the original die fold and the mallet grip. Remove every
        # star-specific layer, including glints anticipating a return catch.
        out=forge.layers(i,False)
        for k in ('prop_star','dali_palm','fx_sparks'):out.pop(k,None)
        def body():
            thumb._salute(ink,b,s)
            for side in ('far','near'):ink.leg(b,s,side)
            ink.body(b,s)
            ink.arm(b,s,'near')
            ink.face(b['head'][0],s)
            thumb._grin(ink,b,s)
        add(out,who,3,body,-3)
        if i<124:add(out,'fx_sparks',10,lambda:forge._sparks(i,False),-21)
        if s['flash']>.03:
            x,y=b['farHand'][0]
            add(out,'fx_glint',10,lambda:forge._glint(x+10.34,y-21,1.24*s['flash']))
        return out,(s,b)
    if who=='laojiao':
        s,b=lookout(i)
        out={}
        add(out,'prop_laojiaoShadow',1,lambda:carry._shadow(s,b))
        add(out,who,3,lambda:glider._worker(s,b),-3)
        if i<100:
            g=curve(i,76,0,81,1,100,0)
            add(out,'laojiao_hands',7,lambda:glider._fingers(s,b,'far',g,curve(i,76,0,83,1,93,0)))
        if i<96:
            # The flight renderer owns the continuation beyond the release.
            add(out,'fx_trail',2,lambda:glider._trail(87,False),-50,1-ease((i-87)/9))
    else:
        s,b=chuckle(i)
        out={}
        def shade():
            ink.oval('36201831',b['spine'][0][0]+1,96.86,30,3.25)
            for k in ('far','near'):
                ink.oval('58201831',b[k+'Boot'][0][0]+1,98-(k=='far'),13,1.57)
        add(out,'prop_aliuShadow',1,shade)
        add(out,who,4,lambda:forge._body(s,b),-3)
        if i<99:
            puff=gum._pose(i,False)[5]*(1-ease((i-90)/9))
            add(out,'aliu_cheeks',5,lambda:gum._puff(s,b,puff),-3,ease(2.31*puff))
    if s.get('over',0)>0:add(out,who+'_hand',8,lambda:carry._raised_hand(s,b),-3)
    return out,(s,b)

def lifting(who,s,b,n):
    # Retract the thumb into the closed fist before the balance fingers spread.
    if who=='dali' and n<4 and 'twist' in s:
        s['thumb']*=ease(1-n/4)
        s['twist']=mix(s['twist'],s['farWrist'],ease(n/4))
        thumb._salute(ink,b,s)
        for side in ('far','near'):ink.leg(b,s,side)
        ink.body(b,s)
        ink.arm(b,dict(s,sway=s['nearWrist']/5),'near')
        ink.face(b['head'][0],s)
        thumb._grin(ink,b,s)
    else:
        pickup.draw(ink,b,s)

def recover(who,i,bank,last,origin,targets):
    def hands(b):
        return [round(2*a) for k in ('nearHand','farHand') for a in b[k][0]]
    steps=[]
    for n in range(1,9):
        s,b=handoff.transition(origin,targets[n],n)
        sig=handoff.signature(s,b)
        if i>=CLIPS[who][1]:
            sig.extend([10*s.get('thumb',0),.2*s.get('twist',0),6*s.get('smile',0)])
        if n not in last or i==CLIPS[who][1] or any(abs(a-z)>.82 for a,z in zip(sig,last[n][0])):
            body=handoff.render(bank,who,3,lambda:lifting(who,s,b,n))
            assert body
            last[n]=(sig,body)
        parts=[last[n][1]]
        if who=='dali':
            s['tool']=origin[0]['tool']*ease(1-n/7)
            if s['tool']:
                grip=handoff.render(bank,'dali_grip',7,lambda:forge._fingers(s,b))
                if grip:parts.append(grip)
            if 118<i<CLIPS[who][1] and n<7:
                def palm():
                    ink.ctx.saveLayerAlpha(None,round(255*ease(1-n/7)))
                    forge._palm(s,b,i)
                    ink.ctx.restore()
                hand=handoff.render(bank,'dali_palm',8,palm)
                if hand:parts.append(hand)
        elif s.get('over',0)>0 and n<8:
            s['watch']=who=='laojiao'
            s['over']=origin[0]['over']*ease((8-n)/3)
            hand=handoff.render(bank,who+'_hand',8,lambda:carry._raised_hand(s,b))
            if hand:parts.append(hand)
        steps.append(dict(parts=parts,hands=hands(b)))
    return dict(start=hands(origin[1]),steps=steps)

def pack(skin,output=res/'Visits'):
    who='dali' if skin=='night' else skin
    identities.install(who)
    if skin=='night':identities.night.night_shift()
    art,cue,length=CLIPS[who]
    folder=output/skin/'send'
    bank=Bank(folder)
    lifts=Bank(folder/'Pickup')
    frames=[]
    pickups=[]
    last={}
    targets=pickup.clips(cards.home)['pickup']
    prefix=json.loads((res/'Toys'/skin/'tracks.json').read_text())['ordinary']
    for i in range(length):
        if i<cue:
            layers=art.layers(i,False)
            pose=handoff.pose(who,i,False)
        else:
            layers,pose=follow(who,i)
        parts=[]
        for name,(tile,x,y,z) in layers.items():
            l,t,r,d=tile.getbbox()
            x=round(2*x)+l
            y=round(2*y)+t
            tile=tile.crop((l,t,r,d))
            assert x>=-48 and y>=-128 and x+tile.width<=224 and y+tile.height<=203,(who,i,name,x,y,tile.size)
            parts.append(dict(name=name,id=bank.add(tile,True),x=x,y=y,z=z))
        assert any(p['name']==who for p in parts)
        if i<cue:assert parts==prefix[i],(who,i,parts,prefix[i])
        else:assert not any(p['name'] in ('prop_glider','prop_bubble','prop_star') for p in parts)
        frames.append(parts)
        pickups.append(recover(who,i,lifts,last,pose,targets))
    bank.close()
    lifts.close()
    for path,rows in ((folder,frames),(folder/'Pickup',pickups)):
        dump(path/'tracks.json',dict(ordinary=rows,encore=rows))
    dump(folder/'timing.json',dict(branch=cue-1,peak=cue))
    dump(folder/'socket.json',socket(who,cue))
    print(skin,length,socket(who,cue))

if __name__=='__main__':pack(sys.argv[1])
