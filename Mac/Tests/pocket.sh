#!/bin/bash
# Cross-language replay. This test never links the USB transport or opens a device.
set -euo pipefail
cd "$(dirname "$0")/.."
out="$(python3 ../tools/offscreen_review.py work pocket)"
echo "$out"
app="$PWD/底下那仨.app/Contents"
src=()
for file in Player/*.swift; do
    case "$file" in
        Player/main.swift|Player/MacInputs.swift|Player/MediaState.swift) continue ;;
    esac
    src+=("$file")
done
clang++ -std=c++11 -Wall -Wextra -Werror -pedantic -O2 -I../ESP32/include \
    ../ESP32/src/{Link,Render}.cpp ../ESP32/Tests/Replay.cpp -o "$out/display"
swiftc -swift-version 5 -O -j 6 -parse-as-library "${src[@]}" Pocket/{PocketWire,PocketScene}.swift \
    Tests/{Surface,PocketChecks,PocketFilm}.swift -o "$out/stage"
shasum -a 256 "$app/MacOS/VisitLive" "${src[@]}" Pocket/*.swift ../ESP32/src/*.cpp ../ESP32/include/*.h >"$out/inputs.sha256"
"$out/stage" "$app/Resources" "$out" --projection | tee "$out/projection.log"
"$out/display" --native < "$out/matrix.txt" > "$out/matrix.bin"
if [[ "${1:-}" == "--projection" ]]; then exit 0; fi
"$out/stage" "$app/Resources" "$out" |
    ffmpeg -nostdin -v error -f rawvideo -pixel_format bgra -video_size 1280x552 -framerate 60 -i - \
        -c:v ffv1 -level 3 -threads 3 "$out/mac.mkv"
"$out/display" "$out/display.csv" < "$out/packets.txt" > "$out/display.bin"
python3 Tests/pocketPreview.py "$out" | tee "$out/comparison.log"
