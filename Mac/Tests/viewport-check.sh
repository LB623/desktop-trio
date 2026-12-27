#!/bin/bash
# Compare off-screen SpriteKit against the native-size CPU projection.
# With --paced each run follows wall time. Otherwise ticks use scene time.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ $# -lt 3 || $# -gt 4 ]]; then
    echo "usage: bash Tests/viewport-check.sh app sprig.trio tuque.trio [--paced|--compare|--full]" >&2
    exit 2
fi
mode="${4-}"
case "$mode" in ""|--paced|--compare|--full) ;; *) exit 2;; esac
absolute() {
    python3 -B -c 'import pathlib,sys;print(pathlib.Path(sys.argv[1]).resolve(strict=True))' "$1"
}
app="$(absolute "$1")"
sprig="$(absolute "$2")"
tuque="$(absolute "$3")"
resources="$app/Contents/Resources"
bits="$resources/Friends/shadow.bits"
export TRIO_INK_LIBRARY="$app/Contents/Frameworks/libTrioInk.dylib"
out="$(python3 ../tools/offscreen_review.py work window-render)"
echo "$out"
codesign --verify --deep --strict "$app"
src=()
for file in "$PWD"/Player/*.swift; do
    case "$file" in */main.swift|*/MacInputs.swift|*/MediaState.swift) continue ;; esac
    src+=("$file")
done
src+=("$PWD"/Pocket/{PocketWire,PocketScene}.swift "$PWD"/Tests/Surface.swift)
tests="$PWD/Tests"
cd "$out"
export TMPDIR=.
shasum -a 256 "$app/Contents/MacOS/VisitLive" "$TRIO_INK_LIBRARY" "$sprig" "$tuque" "$bits" "${src[@]}" \
    "$tests"/{ShadowCalibration,ViewportChecks,ViewportMeter}.swift "$tests/viewport-check.sh" > inputs.sha256
compiler=(swiftc -j 2 -swift-version 5 -O -parse-as-library -module-cache-path "$out/modules")
"${compiler[@]}" "$tests/ShadowCalibration.swift" -o ShadowCalibration
./ShadowCalibration shadow.bits --all
cmp shadow.bits "$bits"
"${compiler[@]}" -whole-module-optimization -enable-testing -module-name Trio -emit-module \
    -emit-module-path Trio.swiftmodule -c "${src[@]}" -o Trio.o
for task in ViewportChecks ViewportMeter; do
    "${compiler[@]}" -D TRIO_TEST_MODULE -I . Trio.o "$tests/$task.swift" -o "$task"
done
./ViewportChecks "$resources" "$sprig" "$bits" "$tuque" | tee parity.log
if [[ "$mode" != "--compare" ]]; then
    for n in 1 2 4 5; do
        mkdir "count-$n"
        for run in 1-gpu 2-cpu 3-cpu 4-gpu; do
            echo "guests=$n $run"
            ./ViewportMeter "$resources" "$sprig" "${run#*-}" "$n" "$bits" "$mode" > "count-$n/$run.csv" 2> "count-$n/$run.wire"
        done
    done
    python3 -B - "$out" <<'PY' | tee results.log
import csv
from pathlib import Path
import sys

base = Path(sys.argv[1])
for group in sorted(base.glob("count-*")):
    poses = None
    wire = None
    for source in sorted(group.glob("*.csv")):
        with source.open() as stream:
            data = {int(r["tick"]):r for r in csv.DictReader(stream)}
        assert len(data) == 6904
        now = [r["pose"] for r in data.values()]
        if poses is not None:
            assert now == poses, (source, next(i for i in range(len(now)) if now[i] != poses[i]))
        poses = now
        packet = source.with_suffix(".wire").read_bytes()
        if wire is not None:
            assert wire == packet, source
        wire = packet
        print(group.name, source.stem, "to first tick (ms)", round(float(data[-1]["wallMS"])+float(data[0]["wallMS"]),2))
        for start, stop, label in ((1,3600,"active"), (3601,4800,"return"), (4801,6600,"idle"), (6601,6900,"pause")):
            times = [float(data[i]["wallMS"]) for i in range(start,stop+1)]
            longest = run = 0
            for n in times:
                run = run+1 if n > 1000/60 else 0
                longest = max(longest,run)
            cost = float(data[stop]["cpuSeconds"])-float(data[start-1]["cpuSeconds"])
            mem = tuple(round(int(data[stop][k])/1048576,2) for k in ("physical","graphics","rss","peak"))
            print(f"{label} MiB(physical/graphics/rss/peak) {mem}, CPU {cost:.3f}s,"
                  f" p95 {sorted(times)[len(times)*95//100]:.3f} max {max(times):.3f} ms,"
                  f" over {sum(n > 1000/60 for n in times)} consecutive {longest}")
PY
fi
codesign --verify --deep --strict "$app"
shasum -a 256 -c inputs.sha256 > verified.log
