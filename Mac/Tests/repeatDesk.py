"""Run the same offscreen scenes without pipes, file encoding or an app."""
from pathlib import Path
import csv,hashlib,statistics,subprocess

base=Path(__file__).resolve().parents[1]
bundle=base/'底下那仨·偷看你上班.app/Contents'
digest=hashlib.sha256((bundle/'MacOS/VisitLive').read_bytes()).hexdigest()

def read(path):
    with path.open() as f:return list(csv.DictReader(f))

def measure(rows):
    return [float(r['elapsedMS']) for r in rows]

for title in ('上班离屏','长打接班'):
    out=base/'Review/过程'/title
    result=out/'复测'
    result.mkdir(exist_ok=True)
    receipt=(out/'验收.txt').read_text().splitlines()
    assert digest==receipt[1].split()[0]
    exe=Path(receipt[0])/'play'
    with (result/'回读耗时.txt').open('w') as log:
        def emit(*args):
            print(*args,flush=True)
            print(*args,file=log,flush=True)
        emit(digest,exe)
        for mode in (['relay'] if title=='长打接班' else ['typing','cinema','heat','power','table','drag']):
            rows=read(out/f'{mode}.csv')
            slow=[i for i,t in enumerate(measure(rows)) if t>1000/60]
            if not slow and mode not in ['typing','relay','table']:continue
            emit(mode,'first',[(i,round(measure(rows)[i],3)) for i in slow])
            for n in range(1,4):
                target=result/f'{mode}{n}.csv'
                polls=result/f'polls{n}.csv'
                args=[target,polls] if mode=='relay' else [mode,target]
                subprocess.run([exe,bundle/'Resources',*args],stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,check=True)
                replay=read(target)
                assert len(replay)==len(rows)
                assert all(a[k]==b[k] for a,b in zip(rows,replay) for k in a if k not in ('elapsedMS','blendMS'))
                if mode=='relay':assert read(polls)==read(out/'polls.csv')
                ms=measure(replay)
                emit('PASS',n,'poses/events/ink match','p95',round(statistics.quantiles(ms,n=100)[94],3),
                     'max',round(max(ms),3),'same frames',[(i,round(ms[i],2)) for i in slow],
                     'over',[(i,round(t,2)) for i,t in enumerate(ms) if t>1000/60])
