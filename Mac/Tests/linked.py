"""Check the shipped event banks against real, offscreen SpriteKit output logs."""
import csv, json, re, statistics, zlib
from pathlib import Path
import numpy as np

root=Path(__file__).resolve().parents[1]
res=root/'底下那仨·偷看你上班.app/Contents/Resources/Events'
out=root/'Review/过程/桌面联动'
def read(folder,file):return json.loads((folder/file).read_text())
def rows(name):
    with (out/(name+'.csv')).open() as f:return list(csv.DictReader(f))

lengths=dict(hammer=234,gentle=301,fan=288,parcel=180,delivery=407,evict=354,cart=402,haul=402,stow=402)
landing=dict(delivery=347,evict=298,cart=348,haul=345,stow=345)
hits=blocks=total=0
alltimes=[]
peaks=[]
for who in ('dali','night','aliu','laojiao','props'):
    folder=res/who
    index=read(folder,'index.json')
    bank=(folder/'poses.bin').read_bytes()
    tracks=read(folder,'tracks.json')
    for name,seq in tracks.items():
        assert len(seq)==(1 if name=='park' else lengths[name])
        for i,layers in enumerate(seq):
            assert who=='props' or layers,(name,i,who)
            for p in layers:
                _,_,w,h=index[p['id']]
                assert -232<p['x'] and p['x']+w<612 and -200<p['y'] and p['y']+h<204
    for a,b,w,h in index:
        raw=np.frombuffer(zlib.decompress(bank[a:a+b],wbits=-15),dtype=np.uint8)
        assert len(raw)==4*w*h
        mask=bank[a+b:a+b+(w*h+7)//8]
        assert np.packbits(raw[3::4]>=16,bitorder='little').tobytes()==mask
        hits+=int((raw[3::4]>=16).sum())
        blocks+=1
    if who in ('dali','night'):
        for i in (55,94,137):assert any(q['name']=='prop_hammer' for q in tracks['hammer'][i])
    if who=='props':
        def part(name,i,tag):
            return next(p for p in tracks[name][i] if p['name']==tag)
        def has(name,i,tag):return any(p['name']==tag for p in tracks[name][i])
        for i in range(1,280):
            for key in ('legs','board','cables','fanBase','blades','guard','plug','socket','blueprint'):
                assert has('fan',i,'prop_'+key),(i,key)
        for i in (39,155):assert has('fan',i,'prop_fx_connect')
        assert has('fan',123,'prop_fx_wind')
        for i in (55,94,137):
            for key in ('nail','impact','plank','trestles'):assert has('hammer',i,'prop_'+key)
        for i in range(35,106):assert has('parcel',i,'prop_parcel')
        # Use the deck's alpha centroid. Its thin antialiased outer pixel
        # can appear or disappear without a full pixel of motion.
        def center(piece):
            a,b,w,h=index[piece['id']]
            rgba=np.frombuffer(zlib.decompress(bank[a:a+b],wbits=-15),dtype=np.uint8).reshape(h,w,4)
            return piece['x']+np.average(np.arange(w),weights=rgba[:,:,3].sum(axis=0))
        for key in ('cart','haul','stow'):
            assert tracks[key][-1]==tracks['park'][0]
            # Forward and reverse indicators energize while the axle is stationary.
            start,back=(76,318) if key=='cart' else (78,316)
            for frame in (start,back):
                before=part(key,frame-10,'prop_motor')
                lit=part(key,frame,'prop_motor')
                assert before['id']!=lit['id']
                assert part(key,frame-10,'prop_trolley')['x']==part(key,frame,'prop_trolley')['x']
            assert part(key,start,'prop_motor')['id']!=part(key,back,'prop_motor')['id']
            assert part(key,190,'prop_motor')['z']<part(key,190,'prop_trolley')['z']
            if key!='cart':assert tracks[key][0]==tracks['park'][0]
            start,end={'cart':(170,245),'haul':(157,257),'stow':(166,246)}[key]
            grips=[center(part(key,i,'prop_freight'))-center(part(key,i,'prop_trolley')) for i in range(start,end+1)]
            mean=statistics.median(grips)
            deviation=max(abs(v-mean) for v in grips)
            print(f'{key} load vs deck centroid, max deviation {deviation:.3f} px')
            assert deviation<1,(key,min(grips),max(grips))
            assert all(has(key,i,'prop_wheels') for i in range(start,end+1))
        print('PASS all nine fan parts, circuit flashes, three nail impacts, palm parcel, deck and load lock, pre-roll drive lights, cart continuity')
print(f'PASS {blocks} unique packed sprites, {hits} solid pixels. All coverage masks match RGBA, margins intact.')
for name,n in lengths.items():
    slow=rows(name+'half')
    orig=rows(name)
    assert len(slow)==len(orig)*2
    keys=['beat','i','dali','aliu','laojiao','props','deliveries','height','seated']
    for a,b in zip(orig,slow[::2]):
        assert all(a[k]==b[k] for k in keys),(name,a['frame'])
    start=152 if name=='gentle' else 80
    seq=orig[start:start+n]
    if name!='delivery':
        beat='hammer' if name=='gentle' else name
        assert all(r['beat']==beat for r in seq)
        assert sorted(set(int(r['i']) for r in seq))==list(range(lengths[beat]))
        if beat=='hammer':
            impact=[next(j for j,r in enumerate(seq) if int(r['i'])==v) for v in (55,94,137,143,181)]
            assert impact[3]-impact[2]==6 and min(impact[1]-impact[0],impact[2]-impact[1])>=21
            print(name,'hammer / cap / settle',impact)
    else:
        assert [r['beat'] for r in seq]==sum(([b]*m for b,m in zip(['reach','raise','ride','lower','release'],[91,49,169,38,60])),[])
    assert orig[start-1]['beat']=='fold' and orig[start+n]['beat']=='open'
    assert n+64<=480
    assert all(int(row['deliveries'])==int(name in landing and j>=start+landing[name]) for j,row in enumerate(orig))
    for tag,data in [(name,orig),(name+'half',slow)]:
        ms=[float(row['renderMS']) for row in data]
        peak=int(re.search(r'(\d+)\s+peak memory footprint',(out/(tag+'.log')).read_text())[1])/1048576
        peaks.append(peak)
        total+=len(ms)
        alltimes+=ms
        print(f'{tag:14}{len(ms):5} frames  p95 {statistics.quantiles(ms,n=100)[94]:.2f} ms, max {max(ms):.2f} ms, >16.67 ms {[j for j,t in enumerate(ms) if t>1000/60]}, peak {peak:.1f} MiB')
print(f'PASS {total} callbacks, {len(lengths)} scenes, all poses, grounded counts and half-speed synchronization. p95 {statistics.quantiles(alltimes,n=100)[94]:.2f} ms, max {max(alltimes):.2f} ms, >16.67 ms {sum(x>1000/60 for x in alltimes)}, peak {max(peaks):.1f} MiB')
