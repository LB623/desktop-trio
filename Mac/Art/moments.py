"""Pack original reaction artwork with the existing ToyBook and pickup format.
Each invocation installs just one costume, e.g. moments.py type night.
"""
import importlib, sys
from archive import Bank, dump, res
import receive, handoff, identities, cards, pickup
import ink

modules={'type':'showtime','cinema':'showtime','heat':'voltage','cell':'voltage','coffee':'coffee'}

def pack(key,skin):
    art=importlib.import_module(modules[key])
    who='dali' if skin=='night' else skin
    identities.install(who)
    if skin=='night':identities.night.night_shift()
    folder=res/'Moments'/skin/key
    length,branch,peak=art.TIMING[key]
    bank=Bank(folder)
    poses=Bank(folder/'Pickup')
    targets=pickup.clips(cards.home)['pickup']
    tracks={}
    pickup_tracks={}
    def pieces(i,boost,s,b,hold=False):
        parts=[]
        def add(name,z,fn,top=0):
            def paint():
                ink.move(0,-top)
                fn()
                ink.end()
            im=ink.render(140,-24,paint)
            box=im.getbbox()
            if not box:return
            l,t,r,d=box
            x,y=l-48,t+round(top*2)
            assert 0<l and r<272 and 0<t and d<204 and y>=-128 and y+d-t<=203, (skin,key,name,i,boost,hold,box,x,y,top)
            assert not hold or not name.startswith('prop_'), (key,name)
            block=(poses if hold else bank).add(im.crop(box),True)
            parts.append(dict(name=name,id=block,x=x,y=y,z=z))
        art.layers(key,who,i,boost,s,b,add,hold=hold)
        assert any(p['name']==who for p in parts),(who,i,hold)
        return parts
    for boost,mode in [(False,'ordinary'),(True,'encore')]:
        frames=tracks[mode]=[]
        lifts=pickup_tracks[mode]=[]
        last={}
        for i in range(length):
            if boost and i<=branch:
                frames.append(tracks['ordinary'][i])
                lifts.append(pickup_tracks['ordinary'][i])
                continue
            pose=art.pose(key,who,i,boost)
            frames.append(pieces(i,boost,*pose))
            steps=[]
            for n in range(1,9):
                s,b=handoff.transition(pose,targets[n],n)
                sig=handoff.signature(s,b)+[s.get('palm',0)*7,s.get('pinch',0)*7]
                # As with the solo toys, reuse a recovery pose only within
                # sub-point joint tolerances, never a performance frame.
                if n not in last or max(abs(v-w) for v,w in zip(sig,last[n][0]))>.72:
                    last[n]=sig,pieces(i,boost,s,b,True)
                steps.append(dict(parts=last[n][1],hands=receive._hands(b)))
            lifts.append(dict(start=receive._hands(pose[1]),steps=steps))
        assert frames[0]==frames[-1],(mode,skin,key,frames[0],frames[-1])
        if key=='type':assert frames[42]==frames[90],(skin,'keyboard loop')
    assert tracks['ordinary']!=tracks['encore'],key
    bank.close()
    poses.close()
    dump(folder/'timing.json',dict(branch=branch,peak=peak))
    dump(folder/'tracks.json',tracks)
    dump(folder/'Pickup'/'tracks.json',pickup_tracks)
    print('PASS',skin,key,length,branch,peak)
if __name__=='__main__':pack(*sys.argv[1:])
