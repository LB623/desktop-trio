#!/bin/bash
# Measure actual worker scenes with their packaged textures, off screen.
set -euo pipefail
if [[ $# != 0 && $# != 2 ]]; then
    echo "Usage: bash Tests/work-meter.sh [Player app]" >&2
    exit 2
fi
if [[ $# == 2 ]]; then
    player="$(cd "$1" && pwd)"
    app="$(cd "$2" && pwd)"
fi
cd "$(dirname "$0")/.."
if [[ $# == 0 ]]; then player="$PWD/Player"; app="$PWD/底下那仨.app"; fi
out="$(python3 ../tools/offscreen_review.py work work-meter)"
echo "$out"
codesign --verify --strict --deep "$app"
export TRIO_INK_LIBRARY="$app/Contents/Frameworks/libTrioInk.dylib"
src=()
for file in "$player"/*.swift; do
    case "$file" in */main.swift|*/MacInputs.swift|*/MediaState.swift) continue ;; esac
    src+=("$file")
done
src+=(Pocket/{PocketScene,PocketWire}.swift Tests/{ViewportMeter,Surface,WorkMeter}.swift)
flags=(-D TRIO_WORK_METER)
if test -f "$player/WorkSurface.swift"; then flags+=(-D TRIO_WORK_PLANES); fi
shasum -a 256 "$app/Contents/MacOS/VisitLive" "$TRIO_INK_LIBRARY" "${src[@]}" >"$out/inputs.sha256"
swiftc -swift-version 5 -O -parse-as-library -whole-module-optimization -j 1 \
    "${flags[@]}" "${src[@]}" -o "$out/meter"
for mode in one table four six eight; do
    "$out/meter" "$app/Contents/Resources" "$mode" >"$out/$mode.csv" 2>"$out/$mode.cost" ||
        { cat "$out/$mode.cost" >&2;exit 1; }
    cat "$out/$mode.cost"
done
shasum -a 256 -c "$out/inputs.sha256" >"$out/verified.log"
python3 - "$out" <<'PY' | tee "$out/summary.log"
from pathlib import Path
import csv,sys
for file in sorted(Path(sys.argv[1]).glob('*.csv')):
    with file.open() as stream:
        rows=list(csv.DictReader(stream))
    assert len(rows)==(6601 if file.stem in ('six','eight') else 3601)
    active=rows[3600]
    use=[float(r['ms']) for r in rows[1:]]
    longest=run=0
    for t in use:
        run=run+1 if t>1000/60 else 0
        longest=max(longest,run)
    mem=[round(int(active[k])/1048576,2) for k in ('physical','rss','graphics')]
    cpu=float(active['cpuSeconds'])-float(rows[0]['cpuSeconds'])
    print(file.stem,'60s physical/rss/graphics MiB',*mem,'CPU seconds',round(cpu,2),
          'peak MiB',round(int(rows[-1]['peak'])/1048576,2),
          'first/p95(1-3600)/max(all) ms',round(float(rows[0]['ms']),2),
          round(sorted(use[:3600])[3420],2),round(max(use),2),
          'over',sum(t>1000/60 for t in use),'longest',longest)
PY
