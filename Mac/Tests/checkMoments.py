"""Verify all shipped action, pickup and contact tracks without starting AppKit."""
import hashlib,json,zlib
from pathlib import Path
import numpy as np

root=Path(__file__).resolve().parents[1]
path=root/'底下那仨·偷看你上班.app/Contents'
print('VisitLive',hashlib.sha256((path/'MacOS/VisitLive').read_bytes()).hexdigest())

def read(folder,name):
    return json.loads((folder/(name+'.json')).read_bytes())

def inspect(folder):
    buf=(folder/'poses.bin').read_bytes()
    index=read(folder,'index')
    for i,(offset,n,w,h) in enumerate(index):
        end=offset+n
        raw=zlib.decompress(buf[offset:end],wbits=-15)
        assert len(raw)==4*w*h
        mask=np.packbits(np.frombuffer(raw,np.uint8)[3::4]>=16,bitorder='little').tobytes()
        assert mask==buf[end:end+len(mask)],(folder,i)
    return index

def check(parts,idx,hold=False):
    assert parts
    for p in parts:
        _,_,w,h=idx[p['id']]
        assert -48<=p['x']<=224-w and -128<=p['y']<=203-h,(p,w,h)
        if hold:assert not p['name'].startswith('prop_')

frames=sprites=0
for skin in ('dali','night','aliu','laojiao'):
    for key in ('coffee','cell','type','heat','cinema'):
        b=path/'Resources/Moments'/skin/key
        for f in b.rglob('*'):
            if f.is_file():
                origin=root/f.relative_to(path)
                assert hashlib.sha256(origin.read_bytes()).digest()==hashlib.sha256(f.read_bytes()).digest()
        timing=read(b,'timing')
        t=read(b,'tracks')
        holds=read(b/'Pickup','tracks')
        bank=inspect(b)
        release=inspect(b/'Pickup')
        sprites+=len(bank)+len(release)
        k=timing['branch']+1
        for d in [t,holds]:
            assert d['ordinary'][:k]==d['encore'][:k]
        assert t['ordinary'][timing['peak']]!=t['encore'][timing['peak']]
        for name in ('ordinary','encore'):
            clip=t[name]
            assert len(clip)==len(holds[name]) and clip[0]==clip[-1]
            if key=='type':assert clip[42]==clip[90]
            frames+=len(clip)
            for pose,grip in zip(clip,holds[name]):
                check(pose,bank)
                assert len(grip['steps'])==8
                for step in grip['steps']:check(step['parts'],release,True)
        print('PASS',skin,key,len(clip)*2,'poses,',len(clip)*16,'pickup steps')
print('PASS',frames,'poses,',frames*8,'pickup steps,',sprites,'sprite masks, source bytes, bounds, branch joins and loops')
