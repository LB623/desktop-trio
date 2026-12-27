"""Compare both night-shift rigs against their uncompressed daytime banks."""
from pathlib import Path
import json
import sys
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'Art'))
from archive import res
from compact import Original, compatible
import cards, gum, identities, ink, shifts, turn


def pairs(who,art):
    base=res/'Characters'/who/'Skins'
    yield base/'classic',base/'night'
    for group in ('Show','Events','Hatch'):
        yield res/group/who,res/group/art
    for group,clips in [('Toys',['']),('Moments',['cell','cinema','coffee','heat','type']),
                        ('Visits',['send','catch','reply'])]:
        for clip in clips:
            for part in ('','Pickup'):
                yield res/group/who/clip/part,res/group/art/clip/part


def faces(skin):
    # Lift the helmet outside the canvas to compare eyelids, eyes, jaw and whiskers.
    identities.install_art(skin)
    def render(draw):
        return ink.render(88,0,draw).tobytes()
    frames=[]
    for blink,smile in ((0,0),(1,0),(0,1)):
        state=dict(cards.home[0],helmet=170,blink=blink,smile=smile,pupil=True)
        frames.append(render(lambda:ink.face((44,43),state)))
    for yaw in (-1,-.4,0,.4,1):
        frames.append(render(lambda:turn._head(ink,44,43,yaw,0,170,-1,.2,0,.1)))
    return frames


def check(who,day,night):
    assert compatible(day,night),night
    for f in day.iterdir():
        if f.name not in ('index.json','pictures.json') and (f.suffix=='.json' or f.name=='hit.bin'):
            assert f.read_bytes()==(night/f.name).read_bytes(),(night,f.name)
    a,b=Original(day),Original(night)
    pixels=0
    changed=set()
    for i in range(len(a.blocks)):
        old,new=a.read(i),b.read(i)
        assert not ((old^new)>>24).any(),(night,i,'alpha')
        pixels+=len(old)
        if (old!=new).any():
            changed.add(i)
    assert changed,night
    cuffs=set()
    if (day/'tracks.json').exists():
        tracks=json.loads((day/'tracks.json').read_bytes())
        for branch,rows in tracks.items():
            for frame,row in enumerate(rows):
                steps=row['steps'] if isinstance(row,dict) else [{'parts':row}]
                for beat in steps:
                    for part in beat['parts']:
                        i,name=part['id'],part['name']
                        if i not in changed or name in (who,'prop_'+who+'Helmet'):
                            continue
                        # gum.layers clips the whole arm around the wrist. If only
                        # cuff paints are restored, that layer must match exactly.
                        assert name=='aliu_hand' and day in (res/'Toys/aliu',res/'Visits/aliu/send'),(day,name,i)
                        if i not in cuffs:
                            boost=day==res/'Toys/aliu' and branch=='encore'
                            tile=gum.layers(frame,boost)[name][0]
                            assert tile.crop(tile.getbbox()).tobytes()==a.read(i).tobytes(),(day,name,i)
                            cuffs.add(i)
    print(night.relative_to(res),len(a.blocks),'sprites,',len(cuffs),'cuff crops')
    return len(a.blocks),pixels,len(cuffs)


def main():
    banks=sprites=pixels=crops=0
    for who,key in [('aliu','indigo'),('laojiao','ember')]:
        assert faces(who)==faces(key),who
        fabric={'d19869','f4d6aa','fff0ce','ffe4bc','fff9dd','deb58b','ffefcd'}
        other={k:v for k,v in shifts.INDIGO.items() if k not in fabric}
        with patch.dict(shifts.INDIGO,other,clear=True):
            identities.install_art(key)
            for day,night in pairs(who,key):
                n,size,cuffs=check(who,day,night)
                banks+=1
                sprites+=n
                pixels+=size
                crops+=cuffs
    print('PASS',banks,'pairs',sprites,'sprites',pixels,'pixels',crops,'wrist crops')


if __name__=='__main__':
    main()
