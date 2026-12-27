"""Build seekable, lossless sprite banks. Only poses on screen need RGBA storage."""
from pathlib import Path
import hashlib, json, os, sys, zlib
import numpy as np

res=Path(__file__).resolve().parent/'Generated'

def dump(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, separators=(',',':')))

class Bank:
    def __init__(self,folder):
        folder.mkdir(parents=True,exist_ok=True)
        self.folder=folder
        self.out=(folder/'poses.bin').open('wb')
        self.blocks=[]
        self.saved={}
        self.pictures=[]
        self.commands=(folder/'pictures.bin').open('wb') if os.environ.get('TRIO_PICTURES')=='1' else None

    def picture(self,im,raw):
        source=im.info.get('trio_picture')
        if not source:
            return None
        picture,full=source
        x=y=0
        if im.size!=full.size:
            before,after=full.getbbox(),im.getbbox()
            if not before or not after:
                return None
            x,y=before[0]-after[0],before[1]-after[1]
            if x<0 or y<0 or x+im.width>full.width or y+im.height>full.height:
                return None
        # A composite, a flipped drawing, or an edited layer needs the
        # original pixel codec. Never guess its transform from the bounds.
        expected=full.crop((x,y,x+im.width,y+im.height))
        if self.folder.parent.name=='Friends':
            # Match the explicit transparent-pixel reset in friends.sample.
            data=np.array(expected)
            data[data[:,:,3]==0,:3]=4
            expected=data
        if expected.tobytes()!=raw:
            return None
        data=bytes(picture.serialize())
        offset=self.commands.tell()
        self.commands.write(data)
        entry=[offset,len(data),*full.size,x,y]
        if im.info.get('trio_clear'):
            entry.append(1)
        return entry

    def add(self,im,hit=False):
        assert im.mode=='RGBA'
        raw=im.tobytes()
        key=(im.size,hashlib.sha256(raw).digest())
        if key in self.saved: return self.saved[key]
        n=self.saved[key]=len(self.blocks)
        if self.commands:
            self.pictures.append(self.picture(im,raw))
        offset=self.out.tell()
        # Apple's COMPRESSION_ZLIB uses the raw DEFLATE bitstream.
        zip=zlib.compressobj(level=2,wbits=-15)
        self.out.write(zip.compress(raw)+zip.flush())
        size=self.out.tell()-offset
        if hit:
            alpha=np.asarray(im.getchannel('A'))
            self.out.write(np.packbits(alpha>=16,bitorder='little').tobytes())
        self.blocks.append([offset,size,*im.size])
        return n

    def close(self):
        self.out.close()
        dump(self.folder/'index.json',self.blocks)
        if self.commands:
            self.commands.close()
            dump(self.folder/'pictures.json',self.pictures)
            print(self.folder.name,sum(p is not None for p in self.pictures),'pictures',flush=True)
        print(self.folder.name,len(self.blocks),'unique sprites',flush=True)

def show(skin):
    import identities
    who,_=identities.install_art(skin)
    import cards,carry
    folder=res/'Show'/skin
    bank=Bank(folder)
    tracks={}
    def track(name,src,count):
        frames=tracks[name]=[]
        for i in range(count):
            items=[]
            for key,(im,left,top,z) in src.layers(who,name,i).items():
                rect=im.getbbox()
                if not rect:continue
                x=round(left*2)+rect[0]
                y=round(top*2)+rect[1]
                tile=im.crop(rect)
                assert x>=0 and x+tile.width<=612 and y>=-200 and y+tile.height<=204,(who,name,i,key,x,y,tile.size)
                items.append(dict(name=key,id=bank.add(tile,True),x=x,y=y,z=z))
            frames.append(items)
    for name,count in dict(open=32,deal=180,caught=156,work=120,peek=44,resume=48,close=32).items():
        track(name,cards,count)
    if who=='aliu':
        for name,count in dict(yawn=121,tea=45,wait=72,ride=169).items():
            track(name,carry,count)
        dump(folder/'height.json',[int(carry.rise(i)) for i in range(169)])
    if who in ('laojiao','dali'): track('brace',carry,169)
    if who=='laojiao': track('watch',carry,115)
    bank.close()
    dump(folder/'tracks.json',tracks)

if __name__=='__main__':
    for who in sys.argv[1:]: show(who)
