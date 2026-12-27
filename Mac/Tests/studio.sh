#!/bin/bash
# Run with the two sample projects from the matching Studio release.
# No app, system events, hardware port or real adoption slot is used.
set -euo pipefail
samples="$(cd "$1" && pwd)"
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
board=../ESP32
if [[ -d ESP32 ]]; then board=ESP32; fi
app="$PWD/底下那仨.app/Contents"
out="$(python3 ../tools/offscreen_review.py work studio)"
echo "$out"
codesign --verify --strict --deep "$PWD/底下那仨.app"
cmp Studio/Studio.html "$app/Resources/Studio.html"
src=()
for file in Player/*.swift; do
    case "$file" in
        Player/main.swift|Player/MacInputs.swift|Player/MediaState.swift) continue ;;
    esac
    src+=("$file")
done
src+=(Pocket/{PocketWire,PocketScene}.swift Tests/{Surface,FriendChecks,PersonalFilm}.swift)
cpp=("$board"/src/{Link,Render}.cpp "$board"/Tests/Replay.cpp)
shasum -a 256 "$app/MacOS/VisitLive" "$app/Resources/Studio.html" "$samples"/{sprig,tuque}.trio \
    "$board"/src/Friends.inc "$board"/include/*.h "$board"/Tests/VirtualBus.h \
    "$app"/Resources/Friends/*.{png,json} "$app"/Resources/Friends/*/*.{json,bin} \
    Tests/{studio.sh,personalPreview.py,friendPreview.py,windowsill.py,alpha.py} \
    "${src[@]}" "${cpp[@]}" >"$out/inputs.sha256"
swiftc -swift-version 5 -O -whole-module-optimization -j 1 -parse-as-library "${src[@]}" -o "$out/personal"
clang++ -std=c++11 -Wall -Wextra -Werror -pedantic -O2 -I"$board/include" "${cpp[@]}" -o "$out/lcd"
"$out/personal" "$app/Resources" "$out" "$samples/sprig.trio" "$samples/tuque.trio" >"$out/scene.bgra"
"$out/lcd" --portrait <"$out/packets.txt" >"$out/lcd.bin"
if [[ -f "$samples/intro.mp4" ]]; then
    Art/.venv/bin/python -B Tests/personalPreview.py "$out" "$samples/intro.mp4"
fi
shasum -a 256 -c "$out/inputs.sha256" >"$out/verified.log"
