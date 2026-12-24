#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
work="$1"
res="$PWD/底下那仨·偷看你上班.app/Contents/Resources"
out=Review/过程/桌面联动/首帧复测
mkdir -p "$out"
for i in 1 2 3 4 5; do
  "$work/test" "$res" fan "$out/fan$i.csv" >/dev/null
done
python3 - "$out" <<'PY' | tee "$out/复测.txt"
from pathlib import Path
import sys,csv,statistics
out=Path(sys.argv[1])
def read(p):
    with p.open() as f:return list(csv.DictReader(f))
ref=read(out.parent/'fan.csv')
for file in [out.parent/'fan.csv',*sorted(out.glob('*.csv'))]:
    rows=read(file)
    assert len(ref)==len(rows)==433
    for row,r in zip(rows,ref):
        for k in ('beat','i','dali','aliu','laojiao','props'):assert row[k]==r[k]
    times=[float(r['renderMS']) for r in rows]
    print(f"{file.name} opening frame {times[0]:.2f} ms, all subsequent frames max {max(times[1:]):.2f} ms, fan max {max(times[80:368]):.2f} ms, over budget {[i for i,t in enumerate(times) if t>1000/60]}")
PY
