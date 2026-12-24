#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
work="$1"
app="$PWD/底下那仨·偷看你上班.app/Contents"
out=Review/过程/桌面联动/躺车半速复测
mkdir -p "$out"
for i in 1 2 3; do
    "$work/test" "$app/Resources" stowhalf "$out/stowhalf$i.csv" >/dev/null
done
{
    shasum -a 256 "$app"/MacOS/VisitLive
    python3 - "$out" <<'PY'
from pathlib import Path
import sys,statistics,csv
out=Path(sys.argv[1])
def read(p):
    with p.open() as f:return list(csv.DictReader(f))
base=read(out.parent/'stowhalf.csv')
for p in [out.parent/'stowhalf.csv',*sorted(out.glob('stowhalf*.csv'))]:
    rows=read(p)
    assert len(base)==len(rows)==1094
    for a,b in zip(base,rows):
        assert all(a[k]==b[k] for k in a if k!='renderMS')
    t=[float(row['renderMS']) for row in rows]
    print(f'{p.name} 1094 frames, frame 374 {t[374]:.3f} ms, p95 {statistics.quantiles(t,n=100)[94]:.3f} ms, max {max(t):.3f} ms, over budget {[j for j,v in enumerate(t) if v>1000/60]}')
PY
} | tee "$out/记录.txt"
