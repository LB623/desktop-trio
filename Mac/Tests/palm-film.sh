#!/bin/bash
# Rebuild the trip to the lamp and separate interruption takes. The only
# device is LightBoard with a private stdin/stdout pair and virtual GPIO.
set -euo pipefail
cd "$(dirname "$0")/.."
board=../ESP32
if [[ -d ESP32 ]]; then board=ESP32; fi
board="$(cd "${1:-$board}" && pwd)"
app="$PWD/底下那仨.app/Contents"
out="$(python3 ../tools/offscreen_review.py work palm-film)"
echo "$out"
codesign --verify --strict --deep "$PWD/底下那仨.app"
src=()
for file in "$PWD"/Player/*.swift; do
    case "$file" in
        */main.swift|*/MacInputs.swift|*/MediaState.swift) continue ;;
    esac
    src+=("$file")
done
src+=("$PWD"/Pocket/{PocketWire,PocketScene}.swift "$PWD"/Tests/{Surface,PalmFilm}.swift)
cpp=("$board"/src/{main,Link,Render}.cpp "$board"/Tests/LightBoard.cpp)
shasum -a 256 "$app/MacOS/VisitLive" "$PWD"/{Pocket,Player}/*.swift \
    "$PWD"/Tests/{PalmFilm.swift,Surface.swift,palm-film.sh,palmPreview.py,friendPreview.py} \
    "${cpp[@]}" "$board"/src/Friends.inc "$board"/include/*.h \
    "$board"/Tests/{fakes/*.h,VirtualBus.h} >"$out/inputs.sha256"
(
    cd "$out"
    export TMPDIR=.
    clang++ -std=c++11 -Wall -Wextra -Werror -pedantic -O2 -I"$board/Tests/fakes" -I"$board/include" \
        -DPOCKET_RGB_PINS=100,101,102 -DPOCKET_RGB_INVERT=0 -DPOCKET_LIGHT_PIN=103 \
        -DPOCKET_LIGHT_DARK=50 -DPOCKET_LIGHT_BRIGHT=160 "${cpp[@]}" -o light-board
    swiftc -swift-version 5 -O -j 1 -parse-as-library -module-cache-path cache "${src[@]}" -o film
    render_palm_take() {
        local take="$1"
        shift
        mkdir -p "$take"
        ./film "$app/Resources" "$out/light-board" "$take" "$@" 2>"$take/film.log" |
            ffmpeg -nostdin -v error -f rawvideo -pix_fmt bgra -s 1280x552 -r 60 -i - \
                -c:v ffv1 -level 3 -threads 2 -pix_fmt bgra "$take/mac.mkv" ||
                { tail -20 "$take/film.log"; exit 1; }
    }
    render_palm_take "$out"
    render_palm_take "$out/cuts" --cuts
    shasum -a 256 film light-board {,cuts/}{mac.mkv,palm-film.bin,palm-film.tsv} >raw.sha256
)
Art/.venv/bin/python -B Tests/palmPreview.py "$out" 2>&1 | tee "$out/preview.log"
codesign --verify --strict --deep "$PWD/底下那仨.app"
shasum -a 256 -c "$out/inputs.sha256" >"$out/verified.log"
(cd "$out" && shasum -a 256 -c raw.sha256 >>verified.log)
