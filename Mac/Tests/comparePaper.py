"""Cross-check the two endings against a miss on the same desktop."""
import csv
import hashlib
import json
import statistics
from pathlib import Path

root=Path(__file__).resolve().parents[1]
out=root/'Review/过程'/'串门离屏'
baseline=json.loads(Path(__file__).with_name('references.json').read_text())
binary=root/'底下那仨·偷看你上班.app'/'Contents'/'MacOS'/'VisitLive'
digest=hashlib.sha256(binary.read_bytes()).hexdigest()
assert (out/'验收.txt').read_text().splitlines()[1].split()[0]==digest
print('VisitLive',digest)

def read(file):
    with file.open() as f:return list(csv.DictReader(f))
films={p.stem:read(p) for p in out.glob('*.csv')}
assert len(films)==28
for name,rows in films.items():
    if name.endswith('half'):continue
    slow=films[name+'half']
    assert len(slow)==2*len(rows)
    for i,r in enumerate(slow):
        a=rows[i//2]
        assert r['event']==(a['event'] if i%2==0 else '')
        assert int(r['frame'])==i and all(a[k]==r[k] for k in a if k not in ['frame','event','elapsedMS','blendMS'])
print('PASS 14 pairs, all half speed timelines exactly double length and match non-timing fields')
for mode in ['relay','reverse','stack','up']:
    for speed in ['','half']:
        name=mode+speed
        table=[{k:v for k,v in r.items() if k not in ('elapsedMS','blendMS')} for r in films[name]]
        assert hashlib.sha256(json.dumps(table,sort_keys=True).encode()).hexdigest()==baseline[name]['csv']
        assert hashlib.sha256((out/(name+'.mp4')).read_bytes()).hexdigest()==baseline[name]['mp4']
        print('PASS',name,'all action records and previous release MP4 bytes')
def air(row):
    return tuple(row[k] for k in ['age','duration','air','airInk','x','y','angle'])
base=films['retort']
for name in ['intercept','cheer','slip']:
    rows=films[name]
    n=409 if name=='slip' else 361
    assert all(air(rows[i])==air(base[i]) for i in range(332,n))
    assert rows[n]['air']=='false' and rows[n]['landed']=='true'
    role='laojiao' if name=='slip' else 'aliu'
    assert rows[n][role+'_role']=='reply' and rows[n][role+'_pose']=='30'
    print('PASS',name, n-332,'identical positions, headings, ink counts and times before',role,'landing',n)
assert air(base[361])[4:]==('282.0','134.0','16.0')
for label,seq in [('battle',[name for name in films if name.removesuffix('half') in ['retort','intercept','cheer','slip','mirror','far','stackback','upback','auto']]),('total',films)]:
    times=[float(row['elapsedMS']) for name in seq for row in films[name]]
    print(label,'films',len(seq),'frames',len(times),'p95 %.3f max %.3f ms'%(statistics.quantiles(times,n=100)[94],max(times)))
    print('Over 1/60 s',[(k,r['frame'],round(float(r['elapsedMS']),3)) for k in seq for r in films[k] if float(r['elapsedMS'])>1000/60])
