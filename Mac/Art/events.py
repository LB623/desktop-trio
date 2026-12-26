"""Run once per process because each artist's palette is installed globally."""
from archive import Bank, dump, res
import sys

def pack(skin):
    import identities
    who,_=identities.install_art(skin)
    import hammer,fan,freight
    folder=res/'Events'/skin
    bank=Bank(folder)
    tracks={}
    for name,count in dict(hammer=234,fan=288,**freight.lengths).items():
        if name=='park' and who!='props': continue
        frames=tracks[name]=[]
        src={'hammer':hammer,'fan':fan}.get(name,freight)
        for i in range(count):
            items=[]
            for key,(im,left,top,z) in src.layers(who,name,i).items():
                rect=im.getbbox()
                if not rect:continue
                x=round(left*2)+rect[0]
                y=round(top*2)+rect[1]
                tile=im.crop(rect)
                assert x>-232 and x+tile.width<612 and y>-200 and y+tile.height<204,(who,name,i,key,x,y,tile.size)
                items.append(dict(name=key,id=bank.add(tile,True),x=x,y=y,z=z))
            frames.append(items)
        print(skin,name,len(frames),len(bank.blocks),flush=True)
    bank.close()
    dump(folder/'tracks.json',tracks)

if __name__=='__main__':pack(sys.argv[1])
