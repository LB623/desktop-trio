#!/bin/bash
# A fresh process per build, two continuous laps in each process. Pass the
# baseline work directory as argument three to compare every common frame.
set -euo pipefail
planes=false
if [[ "${1:-}" == --planes ]]; then planes=true; shift; fi
serial=false
if [[ "${1:-}" == --serial-wardrobe ]]; then serial=true; shift; fi
if [[ $# != 0 && $# != 2 && $# != 3 ]]; then
    echo 'Usage: bash Tests/cache-tour.sh [--planes] [--serial-wardrobe] [Player app [baseline-work]]' >&2
    exit 2
fi
if [[ $# -ge 2 ]]; then
    player="$(cd "$1" && pwd)"
    app="$(cd "$2" && pwd)"
fi
baseline=""
if [[ $# == 3 ]]; then baseline="$(cd "$3" && pwd)"; fi
cd "$(dirname "$0")/.."
out="$(python3 ../tools/offscreen_review.py work cache-tour)"
echo "$out"
if [[ $# == 0 ]]; then player="$PWD/Player"; app="$PWD/底下那仨.app"; fi
export TMPDIR="${out#"$PWD"/}/" CLANG_MODULE_CACHE_PATH="$out/modules" SWIFT_MODULECACHE_PATH="$out/swift-cache"
codesign --verify --strict --deep "$app"
if [[ -s "$app/Contents/Frameworks/libTrioInk.dylib" ]]; then
    export TRIO_INK_LIBRARY="$app/Contents/Frameworks/libTrioInk.dylib"
fi
src=()
for file in "$player"/*.swift; do
    case "$file" in
        */main.swift|*/MacInputs.swift|*/MediaState.swift) continue ;;
    esac
    src+=("$file")
done
src+=(Pocket/{PocketWire,PocketScene}.swift Tests/{Surface,CacheTour}.swift)
shasum -a 256 "$app/Contents/MacOS/VisitLive" "${src[@]}" Tests/cache-tour.sh >"$out/inputs.sha256"
if [[ "$planes" == true ]]; then
    test -f "$player/WorkSurface.swift"
    src+=(-D TRIO_WINDOW_PLANES)
fi
if [[ "$serial" == false ]] && grep -q 'func prepareWear(' "$player/Stage.swift"; then
    src+=(-D TRIO_BATCH_WEAR)
    echo 'batch' >"$out/wardrobe.txt"
else
    echo 'serial' >"$out/wardrobe.txt"
fi
swiftc -swift-version 5 -O -j 2 -parse-as-library "${src[@]}" -o "$out/tour"
status=0
"$out/tour" "$app/Contents/Resources" >"$out/frames.csv" 2>"$out/tour.log" || status=$?
cat "$out/tour.log"
if [[ "$status" != 0 && "$status" != 73 ]]; then exit "$status"; fi
shasum -a 256 -c "$out/inputs.sha256" >"$out/verified.log"
python3 -B - "$out" "$baseline" "$status" <<'PY' | tee "$out/results.log"
import csv, hashlib, itertools, math, statistics, sys
from pathlib import Path

work = Path(sys.argv[1])
def frames(path):
    with (path / "frames.csv").open() as source:
        rows = list(csv.DictReader(source))
    assert rows and all(int(r["tick"]) == i for i,r in enumerate(rows))
    return rows

data = frames(work)
mib = 1024**2
def p95(samples):
    return sorted(samples)[math.ceil(0.95*len(samples))-1]

with (work / "scenes.csv").open("w") as output:
    table = csv.writer(output)
    table.writerow(["lap","scene","frames","drawP95","drawMax","drawWorstN","readP95","readMax",
                    "peakMiB","lastMiB","residentMiB","lastResidentMiB","pixels","hits","packet"])
    for key, group in itertools.groupby(data, lambda r: (r["lap"],r["scene"])):
        block = list(group)
        draw = [float(r["drawMS"]) for r in block]
        read = [float(r["readMS"]) for r in block]
        phys = [int(r["footprint"])/mib for r in block]
        rss = [int(r["resident"])/mib for r in block]
        hashes = [hashlib.sha256("".join(r[k] for r in block).encode()).hexdigest()
                  for k in ("pixels","hits","packet")]
        table.writerow([*key,len(block),p95(draw),max(draw),draw.index(max(draw)),p95(read),max(read),
                        max(phys),statistics.median(phys[-60:]),max(rss),statistics.median(rss[-60:]),*hashes])
        print(*key,len(block),f"p95 {p95(draw):.2f} ms max {max(draw):.2f} ms",
              f"peak {max(phys):.1f} MiB last60 {statistics.median(phys[-60:]):.1f} MiB")
limited = int(sys.argv[3]) == 73
if not limited:
    assert data[-1]["lap"] == "2" and data[-1]["scene"] == "settle" and data[-1]["n"] == "179"
print("LIMIT" if limited else "COMPLETE",len(data),"frames",
      *(f"{k} {max(int(r[k]) for r in data)/mib:.1f} MiB" for k in ("footprint","resident","maxRSS")))
if sys.argv[2]:
    previous = frames(Path(sys.argv[2]))
    assert len(data) >= len(previous), "candidate ended before baseline"
    for old,new in zip(previous,data):
        for key in ("lap","scene","n","event","pixels","hits","packet"):
            assert old[key]==new[key], (old["tick"],old["scene"],key,old[key],new[key])
    print("MATCH",len(previous),"common frames including exact BGRA, contact samples and LCD packets")
PY
exit "$status"
