#!/bin/bash
# Compare repeated and concurrent prepared layers with each bank's uncached
# RGBA decoder, including transparent pixels and a rebuilt same-name path.
set -euo pipefail
cd "$(dirname "$0")/.."
app="${1:-底下那仨.app}"
out="$(python3 ../tools/offscreen_review.py work pose-check)"
echo "$out"
export TMPDIR="${out#"$PWD"/}/"
codesign --verify --deep --strict "$app"
export TRIO_INK_LIBRARY="$app/Contents/Frameworks/libTrioInk.dylib"
src=()
for file in Player/*.swift; do
    case "$file" in */main.swift|*/MacInputs.swift|*/MediaState.swift) continue ;; esac
    src+=("$file")
done
src+=(Pocket/{PocketWire,PocketScene}.swift Tests/Surface.swift)
shasum -a 256 "$app/Contents/MacOS/VisitLive" "$TRIO_INK_LIBRARY" \
    "${src[@]}" Tests/{PoseChecks,SeatMemory}.swift Tests/pose-check.sh > "$out/inputs.sha256"
flags=(-swift-version 5 -D TRIO_CYCLE_TEST -O -j 2 -whole-module-optimization
       -parse-as-library -module-cache-path "$out/modules")
swiftc "${flags[@]}" -enable-testing -emit-module -module-name Trio \
    -emit-module-path "$out/Trio.swiftmodule" -c "${src[@]}" -o "$out/Trio.o"
for test in PoseChecks SeatMemory; do
    swiftc "${flags[@]}" -D TRIO_TEST_MODULE -I "$out" "$out/Trio.o" "Tests/$test.swift" -o "$out/$test"
done
"$out/PoseChecks" "$app/Contents/Resources" "$out" --all 2>&1 | tee "$out/check.log"
for mode in base discard; do
    "$out/SeatMemory" "$app/Contents/Resources" "--$mode" > "$out/$mode.csv" 2> "$out/$mode.log" ||
        { cat "$out/$mode.log"; exit 1; }
    cat "$out/$mode.log"
done
cmp "$out/base.log" "$out/discard.log"
codesign --verify --deep --strict "$app"
shasum -a 256 -c "$out/inputs.sha256" > "$out/verified.log"
