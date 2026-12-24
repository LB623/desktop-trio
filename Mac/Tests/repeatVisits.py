"""Repeat slow clips with the same compiled runner and compare timing-independent fields."""
from pathlib import Path
import csv, hashlib, subprocess, statistics
base=Path(__file__).resolve().parents[1]
out=base/'Review/过程/串门离屏'
dest=out/'复测'
dest.mkdir(exist_ok=True)
res=base/'底下那仨·偷看你上班.app/Contents/Resources'
receipt=(out/'验收.txt').read_text().splitlines()
work=Path(receipt[0])
exe=work/'play'
assert hashlib.sha256((res.parent/'MacOS/VisitLive').read_bytes()).hexdigest()==receipt[1].split()[0]
def read(path):
    with open(path) as f:return list(csv.DictReader(f))
def measure(rows):
    return [float(r['elapsedMS']) for r in rows]
for file in sorted(out.glob('*.csv')):
    kind=file.stem
    rows=read(file)
    slow=[i for i,t in enumerate(measure(rows)) if t>1000/60]
    if not slow:continue
    expr='+'.join(f'eq(n,{i})' for i in slow)
    select=['-vf',f"select='{expr}'",'-fps_mode','passthrough','-pix_fmt','bgra','-f','rawvideo','-']
    ff=['ffmpeg','-nostdin','-v','error','-threads','2']
    ref=subprocess.check_output(ff+['-i',str(work/(kind+'.mkv'))]+select)
    assert len(ref)==1280*552*4*len(slow)
    print(kind,'first',[(i,round(measure(rows)[i],3)) for i in slow],flush=True)
    for trial in range(1,4):
        path=dest/f'{kind}-{trial}.csv'
        with subprocess.Popen([exe,res,kind,path],stdout=subprocess.PIPE,stderr=subprocess.PIPE) as run:
            raw=subprocess.check_output(ff+['-pix_fmt','bgra','-video_size','1280x552','-r','60','-f','rawvideo','-i','-']+select,stdin=run.stdout)
            assert run.wait()==0 and raw==ref,(kind,trial)
        rpt=read(path)
        assert len(rows)==len(rpt)
        assert all(a[k]==b[k] for a,b in zip(rows,rpt) for k in a if k not in ('elapsedMS','blendMS'))
        ms=measure(rpt)
        print('PASS',trial,'CSV and pixels match',[(i,round(ms[i],3)) for i in slow], 'p95',round(statistics.quantiles(ms,n=100)[94],3),'peak',round(max(ms),3),'over',[(i,round(t,3)) for i,t in enumerate(ms) if t>1000/60],flush=True)
