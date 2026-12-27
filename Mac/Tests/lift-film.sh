#!/bin/bash
# Three independent stages and the firmware display on the virtual bus.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
app="$PWD/底下那仨.app"
codesign --verify --strict --deep "$app"
export TRIO_INK_LIBRARY="$app/Contents/Frameworks/libTrioInk.dylib"
out="$(python3 ../tools/offscreen_review.py work lift-film)"
echo "$out"
firmware=../ESP32
if [[ -f ESP32/Tests/Replay.cpp ]]; then firmware=ESP32; fi
cxx=("$firmware"/src/{Link,Render}.cpp "$firmware"/Tests/Replay.cpp)
src=()
for file in Player/*.swift; do
    case "$file" in Player/main.swift|Player/MacInputs.swift|Player/MediaState.swift) continue ;; esac
    src+=("$file")
done
src+=(Pocket/{PocketWire,PocketScene}.swift)
shasum -a 256 "$app/Contents/MacOS/VisitLive" "$TRIO_INK_LIBRARY" "${src[@]}" \
    "${cxx[@]}" "$firmware"/include/*.h "$firmware"/src/*.inc "$firmware"/Tests/VirtualBus.h \
    Tests/DreamFilm.swift Tests/{liftPreview,lightPreview}.py >"$out/inputs.sha256"
clang++ -std=c++11 -Wall -Wextra -Werror -pedantic -O2 -I"$firmware/include" "${cxx[@]}" -o "$out/ram"
swiftc -swift-version 5 -O -j 1 -whole-module-optimization -enable-testing -module-name Trio \
    -emit-module -emit-module-path "$out/Trio.swiftmodule" -c -parse-as-library "${src[@]}" -o "$out/Trio.o"
{ echo '@testable import Trio'; cat Tests/DreamFilm.swift; } |
    swiftc -swift-version 5 -O -parse-as-library -I "$out" -D TRIO_LIFT_FILM - "$out/Trio.o" -o "$out/render"
for take in boost pull night dream boosthalf pullhalf nighthalf dreamhalf; do
    size=864x348
    if [[ $take == pull* ]]; then size=1152x348; fi
    echo "$take"
    "$out/render" "$app/Contents/Resources" "$take" "$out/$take.csv" 2>"$out/$take.log" |
        ffmpeg -nostdin -v error -xerror -f rawvideo -pixel_format bgra -video_size "$size" -framerate 60 -i - \
            -threads 2 -c:v ffv1 -level 3 -pix_fmt bgra "$out/$take.mkv" || { cat "$out/$take.log"; exit 1; }
    "$out/ram" "$out/$take-screen.csv" --continuous <"$out/$take.packets" >"$out/$take.bin"
done
Art/.venv/bin/python -B Tests/liftPreview.py "$out" "$out/preview.mp4" | tee "$out/preview.log"
shasum -a 256 -c "$out/inputs.sha256" >"$out/verified.log"
codesign --verify --strict --deep "$app"
echo "$out/preview.mp4"
