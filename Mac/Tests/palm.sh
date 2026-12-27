#!/bin/bash
# From Mac/ or a matching stage copy. Only the private fake board runs.
set -euo pipefail
cd "$(dirname "$0")/.."
board="$(cd "${1:-../ESP32}" && pwd)"
app="$PWD/底下那仨.app/Contents"
out="$(python3 ../tools/offscreen_review.py work palm)"
echo "$out"
src=()
for file in "$PWD"/Player/*.swift; do
    case "$file" in
        */main.swift|*/MacInputs.swift|*/MediaState.swift) continue ;;
    esac
    src+=("$file")
done
src+=("$PWD"/Pocket/{PocketWire,PocketScene}.swift "$PWD"/Tests/{Surface,LanternChecks,PalmChecks}.swift)
cpp=("$board"/src/{main,Link,Render}.cpp "$board"/Tests/LightBoard.cpp)
shasum -a 256 "$app/MacOS/VisitLive" "${src[@]}" "${cpp[@]}" "$board"/src/Friends.inc \
    "$board"/include/*.h "$board"/Tests/{fakes/*.h,VirtualBus.h} "$PWD/Tests/palm.sh" >"$out/inputs.sha256"
cd "$out"
export TMPDIR=.
clang++ -std=c++11 -Wall -Wextra -Werror -pedantic -O2 -I"$board/Tests/fakes" -I"$board/include" \
    -DPOCKET_RGB_PINS=100,101,102 -DPOCKET_RGB_INVERT=0 -DPOCKET_LIGHT_PIN=103 \
    -DPOCKET_LIGHT_DARK=50 -DPOCKET_LIGHT_BRIGHT=160 "${cpp[@]}" -o light-board
swiftc -swift-version 5 -O -j 1 -parse-as-library -module-cache-path cache "${src[@]}" -o checks
./checks "$app/Resources" "$out/light-board" "$out" 2>&1 | tee results.log
shasum -a 256 -c inputs.sha256 >verified.log
