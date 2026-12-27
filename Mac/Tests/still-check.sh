#!/bin/bash
# Compare the pause delegate's scheduling decision against an unconditional
# renderer at the previous cadence. Both paths stay off screen.
set -euo pipefail
cd "$(dirname "$0")/.."
app="${1:-底下那仨.app}"
out="$(python3 ../tools/offscreen_review.py work still-check)"
echo "$out"
export TMPDIR="${out#"$PWD"/}/"
codesign --verify --deep --strict "$app"
if [[ -s "$app/Contents/Frameworks/libTrioInk.dylib" ]]; then
    export TRIO_INK_LIBRARY="$app/Contents/Frameworks/libTrioInk.dylib"
fi
src=()
for file in Player/*.swift; do
    case "$file" in */main.swift|*/MacInputs.swift|*/MediaState.swift) continue ;; esac
    src+=("$file")
done
src+=(Pocket/{PocketWire,PocketScene}.swift Tests/{Surface,StillChecks}.swift)
shasum -a 256 "$app/Contents/MacOS/VisitLive" Player/main.swift "${src[@]}" Tests/still-check.sh > "$out/inputs.sha256"
swiftc -swift-version 5 -O -j 2 -parse-as-library -module-cache-path "$out/modules" "${src[@]}" -o "$out/check"
for mode in gated reference; do
    "$out/check" "$app/Contents/Resources" "--$mode" > "$out/$mode.csv" 2> "$out/$mode.log" ||
        { cat "$out/$mode.log"; exit 1; }
    cat "$out/$mode.log"
done
codesign --verify --deep --strict "$app"
shasum -a 256 -c "$out/inputs.sha256" > "$out/verified.log"
python3 -B - "$out" <<'PY' | tee "$out/results.log"
import csv
from pathlib import Path
import sys

root = Path(sys.argv[1])
rows = []
for mode in ("gated", "reference"):
    with (root / f"{mode}.csv").open() as source:
        rows.append(list(csv.DictReader(source)))
new, old = rows
assert len(new) == len(old) == 900
for a, b in zip(new, old):
    for key in ("tick", "frames", "wire"):
        assert a[key] == b[key], (a["tick"], key)
print("PASS 900 ticks, all worker frames and 375 timed LCD packets")
for mode, frames in [("gated", new), ("reference", old)]:
    print(mode, "tick, physical, graphics ledger, RSS (MiB)")
    for n in (30, 90, 150, 210, 270, 276, 468):
        print(n, *(round(int(frames[n][k]) / 1048576, 2)
                   for k in ("physical", "graphics", "resident")))
PY
