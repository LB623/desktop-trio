"""Independently read back the shipped texture data and recorded scene clocks."""
import csv, hashlib, json, re, zlib
from pathlib import Path
from statistics import quantiles
import numpy as np

root=Path(__file__).resolve().parents[1]
res=root/'底下那仨·偷看你上班.app/Contents/Resources'
out=root/'Review/过程/三人离屏'
def value(path):
    return json.loads(path.read_text())

def rows(mode):
    with (out/(mode+'.csv')).open() as f: return list(csv.DictReader(f))

def decoded(path):
    index=value(path/'index.json')
    file=(path/'poses.bin').read_bytes()
    def unpack(n):
        a,b,w,h=index[n]
        return np.frombuffer(zlib.decompress(file[a:a+b],wbits=-15),dtype=np.uint8).reshape(h,w,4)
    return unpack

total=0
maxmem=0
for name in ['cards','away','lift','break']:
    normal=rows(name)
    half=rows(name+'half')
    for tag,group in [(name,normal),(name+'half',half)]:
        total+=len(group)
        peak=int(re.search(r'(\d+)\s+peak memory footprint',(out/(tag+'.log')).read_text())[1])/1048576
        maxmem=max(maxmem,peak)
        elapsed=[float(r['renderMS']) for r in group]
        print(f'{tag:10} {len(group):4d} frames   p95 {quantiles(elapsed,n=100)[94]:.2f} ms  max {max(elapsed):.2f} ms  >16.67 ms {sum(x>16.67 for x in elapsed)}   peak footprint {peak:.1f} MiB')
    assert len(half)==2*len(normal)
    keys=['beat','i','dali','aliu','laojiao','height','both','seated','alarms','caught','bonus','deliveries','props']
    for i,(a,b) in enumerate(zip(normal,half[::2])):
        for k in keys: assert a[k]==b[k],(name,i,k,a[k],b[k])
print(f'PASS {total} theatre frames. Synchronized actions and props at both speeds, peak process {maxmem:.1f} MiB')
a=rows('away')
assert len([r for r in a if r['dali']=='-'])==480
assert all('prop_legs' in r['props'] and 'prop_board' in r['props'] for r in a if r['beat']=='errand')
assert any(r['aliu'].startswith('yawn') and r['laojiao'].startswith('watch') and r['dali']=='-' for r in a)
print('PASS 480 absent frames with desk, yawn and lookout')
baseline=value(Path(__file__).with_name('references.json'))
for id in ('dali','aliu','laojiao'):
    for skin in (('classic','night') if id=='dali' else ('classic',)):
        folder=res/'Characters'/id/'Skins'/skin
        un=decoded(folder)
        order=value(folder/'order.json')
        # Digest the same RGBA sequence as the 1,499 original atlas tiles.
        pixels=hashlib.sha256()
        for n in range(1499):
            pixels.update(un(order[n]).tobytes())
        assert pixels.hexdigest()==baseline[id+'/'+skin]
        print(f'PASS {id} {skin} all 1499 original RGBA bitmaps match packed data')
for id in ['dali','night','laojiao']:
    folder=res/'Show'/id
    unpack=decoded(folder)
    track=value(folder/'tracks.json')['brace']
    h=value(res/'Show/aliu/height.json')
    side='laojiao' if id=='laojiao' else 'dali'
    for i,layers in enumerate(track):
        piece=next(p for p in layers if p['name']==side)
        im=unpack(piece['id'])
        for x,y in [(384,165.2),(398.1,161.5),(292,184),(331,181.4)]:
            x=round(x)-189
            if id=='laojiao': x=612-x
            y=round(y)-(h[i] if y<180 else 0)
            assert im[y-piece['y'],x-piece['x'],3]>128,(id,i,x,y)
    print(f'PASS {id} 169 loaded poses, four contact points per pose')
