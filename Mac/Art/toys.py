"""One independent bank for every skin. The build never mixes role palettes."""
from archive import res,Bank,dump
from importlib import import_module
import sys

def pack(who):
    import identities
    ident='dali' if who=='night' else who
    identities.install(ident)
    import ink,night
    if who=='night':night.night_shift()
    art=import_module({'dali':'forge','aliu':'gum','laojiao':'glider'}[ident])
    folder=res/'Toys'/who
    bank=Bank(folder)
    tracks={}
    for boost in (False,True):
        frames=tracks['encore' if boost else 'ordinary']=[]
        for i in range(art.LENGTH):
            layers=[]
            for name,(image,x,y,z) in art.layers(i,boost).items():
                crop=image.getbbox()
                if not crop:continue
                x=round(2*x)+crop[0]
                y=round(2*y)+crop[1]
                tile=image.crop(crop)
                assert x>=-48 and y>=-128 and x+tile.width<=224 and y+tile.height<=203,(who,i,name,x,y,tile.size)
                layers.append(dict(name=name,id=bank.add(tile,True),x=x,y=y,z=z))
            assert any(p['name'].startswith(ident) for p in layers),(who,i)
            if boost and i<=art.BRANCH:assert layers==tracks['ordinary'][i],(who,i)
            frames.append(layers)
    bank.close()
    dump(folder/'tracks.json',tracks)
    dump(folder/'timing.json',dict(branch=art.BRANCH,peak=art.PEAK))
    print(who,art.LENGTH,art.BRANCH,art.PEAK)
if __name__=='__main__':pack(sys.argv[1])
