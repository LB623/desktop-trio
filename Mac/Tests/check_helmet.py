"""Check helmet taps against isolated painters and the generated home/blink hit map."""
import json
from math import floor
from pathlib import Path
import re
import sys
import numpy as np

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'Art'))
from archive import res
from compact import Original
import actions, identities, ink


def costumes():
    for file in sorted((root/'Art/Cast/Characters').glob('*/character.json')):
        actor=json.loads(file.read_bytes())
        who=actor['characterID']
        for skin in actor['skins']:
            yield who,skin['skinID'],skin.get('art',who)


def samples():
    clips=actions.actions()
    for who,skin,art in costumes():
        installed=identities.install_art(art)
        assert installed==(who,skin),(who,skin,art,'unknown painter')
        bank=res/'Characters'/who/'Skins'/skin
        spec=json.loads((bank/'scene.json').read_bytes())
        order=json.loads((bank/'order.json').read_bytes())
        src=Original(bank)
        w,h=spec['w'],spec['h']
        bits=np.fromfile(bank/'hit.bin',dtype='u1',count=len(spec['eyes'])*w*h//8)
        hits=np.unpackbits(bits,bitorder='little').reshape(-1,h,w)
        assert len(hits)==sum(len(clips[name]) for name in ('home','blink'))
        for name in ('home','blink'):
            start,length=spec['clips'][name]
            assert length==len(clips[name])
            for j,(s,b) in enumerate(clips[name]):
                frame=start+j
                tile,offset=actions.frame(name,j,clips[name])
                assert tile.tobytes()==src.read(order[frame]).tobytes(),(art,name,j)
                assert offset==spec['x'][frame] and not s['alert']
                def helmet():
                    ink.move(*b['head'][0][:2],s['pitch'])
                    ink.helmet(s)
                    ink.end()
                cap=ink.render(w//2,offset/2,helmet)
                alpha=np.asarray(cap.getchannel('A'))
                ex,ey,fx,fy,t=spec['eyes'][frame]
                y,x=np.nonzero(hits[frame])
                pure=np.all(np.asarray(tile)==np.asarray(cap),axis=2)[y,x]
                # Stage draws the pupils later. Exclude the entire swept rectangle
                # for both of them, using watch() gaze limits and integer centres.
                pupils=np.zeros(x.shape,bool)
                for u,v,q in [(ex,ey,1.),(fx,fy,.8)]:
                    xmin=floor(u-8.7*q+.5)-5*q
                    xmax=floor(u+8.7*q+.5)+5*q
                    ymin=floor(v-3.16*t+.5)-5*t
                    ymax=floor(v+5.16*t+.5)+5*t
                    pupils|=(x+offset+1>xmin)&(x+offset<xmax)&(y+1>ymin)&(y<ymax)
                yield art,frame,x+offset-ex,y-ey,alpha[y,x],pure,pupils
        del src


def main():
    file=Path(__file__).with_name('Helmet.swift')
    if not file.is_file():
        file=root/'Player/Helmet.swift'
    source=file.read_text()
    first=int(re.search(r'let first\s*=\s*(-?\d+)',source)[1])
    limits=np.array(json.loads(re.search(r'let rim\s*:\s*\[Int8\]\s*=\s*(\[[^\]]+\])',source)[1]))
    rebuilt=np.full(len(limits),np.inf)
    counts={}
    for art,frame,x,y,a,pure,pupils in samples():
        column=np.floor(x).astype(int)-first
        inside=(column>=0)&(column<len(limits))
        assert not (pure&~inside).any(),(art,frame,'extend the helmet table')
        blocked=inside&(~pure|pupils)
        np.minimum.at(rebuilt,column[blocked],y[blocked])
        accepted=inside.copy()
        accepted[inside]=y[inside]<limits[column[inside]]
        row=counts.setdefault(art,np.zeros(6,dtype='i8'))
        row+=(1,len(x),accepted.sum(),pure.sum(),(a>=16).sum(),(accepted&blocked).sum())
    assert np.isfinite(rebuilt).all()
    expected=np.floor(rebuilt).astype(int)
    if not np.array_equal(expected,limits):
        print('Rebuilt rim',expected.tolist())
        raise AssertionError('Helmet.swift no longer matches the source artwork')
    total=sum(counts.values())
    print('art frames clickable accepted pure with-fringe false-positive coverage')
    for art,row in [*counts.items(),('TOTAL',total)]:
        print(art,*row,f'{row[2]/row[3]:.4%}')
        assert not row[5] and row[2]>.95*row[3],art
    print('PASS',len(limits),'columns, no mixed colours, faces, hair or moving pupils accepted')


if __name__=='__main__':
    main()
