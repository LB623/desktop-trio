"""Verify all shipped action, pickup and contact tracks without starting AppKit."""
import hashlib,json
from bank import read_index, reader
from liftcheck import read_lift
from pathlib import Path

root=Path(__file__).resolve().parents[1]
path=root/'底下那仨.app/Contents'
print('VisitLive',hashlib.sha256((path/'MacOS/VisitLive').read_bytes()).hexdigest())

def read(folder,name):
    return json.loads((folder/(name+'.json')).read_bytes())

def inspect(folder):
    unpack=reader(folder)
    index=read_index(folder)
    for i,(_,_,w,h) in sorted(enumerate(index),key=lambda item:item[1][0]):
        assert unpack(i).shape==(h,w,4)
    return index

def check(parts,idx,hold=False):
    assert parts
    for p in parts:
        _,_,w,h=idx[p['id']]
        assert -48<=p['x']<=224-w and -128<=p['y']<=203-h,(p,w,h)
        if hold:assert not p['name'].startswith('prop_')

frames=sprites=0
for skin in sorted(folder.name for folder in (path/'Resources/Moments').iterdir() if folder.is_dir()):
    for key in ('coffee','cell','type','heat','cinema'):
        b=path/'Resources/Moments'/skin/key
        for f in b.rglob('*'):
            if f.is_file():
                origin=root/f.relative_to(path)
                assert hashlib.sha256(origin.read_bytes()).digest()==hashlib.sha256(f.read_bytes()).digest()
        timing=read(b,'timing')
        t=read(b,'tracks')
        bank=inspect(b)
        release=inspect(b/'Pickup')
        holds=read_lift(b/'Pickup',len(release))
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
print('PASS',frames,'poses,',frames*8,'pickup steps,',sprites,'sprites, source bytes, bounds, branch joins and loops')
