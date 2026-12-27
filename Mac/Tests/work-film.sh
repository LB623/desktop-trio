#!/bin/bash
# WorkPlane vs. the same updated SKRenderer, then the production LCD driver
# with the virtual I²C bus. No serial transport, desktop or pointer events.
set -euo pipefail
if [[ $# -gt 1 || ( $# == 1 && "${1-}" != "--teahouse" ) ]]; then
    echo 'Usage: bash Tests/work-film.sh [--teahouse]' >&2
    exit 2
fi
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
app="$PWD/底下那仨.app"
codesign --verify --strict --deep "$app"
export TRIO_INK_LIBRARY="$app/Contents/Frameworks/libTrioInk.dylib"
out="$(python3 ../tools/offscreen_review.py work work-film)"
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
    Tests/{Surface,WorkFilm,CrewChecks,CrewFilm,PocketChecks,PocketFilm}.swift Tests/{deskpreview,station,teahouse,lightPreview,workPreview}.py >"$out/inputs.sha256"
clang++ -std=c++11 -Wall -Wextra -Werror -pedantic -O2 -I"$firmware/include" "${cxx[@]}" -o "$out/ram"
swiftc -swift-version 5 -O -j 1 -whole-module-optimization -enable-testing -module-name Trio \
    -emit-module -emit-module-path "$out/Trio.swiftmodule" -c -parse-as-library "${src[@]}" -o "$out/Trio.o"
for name in Crew Pocket; do
    dest="$out/$name"
    mkdir "$dest"
    cp "$out/inputs.sha256" "$dest/"
    { echo '@testable import Trio';cat Tests/{Surface,WorkFilm}.swift "Tests/${name}Checks.swift" "Tests/${name}Film.swift"; } |
        swiftc -swift-version 5 -O -parse-as-library -I "$out" -D TRIO_WORK_FILM -D TRIO_BATCH_WEAR - "$out/Trio.o" -o "$dest/film"
    if [[ "$name" == Crew ]]; then
        args=(--outfits)
        mode=(--continuous)
        video=crew.mkv
    else
        args=()
        mode=()
        video=mac.mkv
    fi
    "$dest/film" "$app/Contents/Resources" "$dest" ${args[@]+"${args[@]}"} 2>"$dest/film.log" |
        ffmpeg -nostdin -v error -xerror -f rawvideo -pixel_format bgra -video_size 1280x552 -framerate 60 -i - \
            -threads 2 -c:v ffv1 -level 3 -pix_fmt bgra "$dest/$video" || { cat "$dest/film.log"; exit 1; }
    "$out/ram" "$dest/display.csv" ${mode[@]+"${mode[@]}"} <"$dest/packets.txt" >"$dest/display.bin"
done
Art/.venv/bin/python -B Tests/workPreview.py "$out/Crew" "$out/Pocket" "$out/preview.mp4" "$@" | tee "$out/preview.log"
shasum -a 256 -c "$out/inputs.sha256" >"$out/verified.log"
