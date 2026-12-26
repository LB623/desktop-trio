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
shasum -a 256 "$app/MacOS/VisitLive" "${src[@]}" Pocket/*.swift ../ESP32/src/*.{cpp,inc} ../ESP32/include/*.h >"$out/inputs.sha256"
"$out/stage" "$app/Resources" "$out" --projection | tee "$out/projection.log"
"$out/display" --native < "$out/matrix.txt" > "$out/matrix.bin"
"$out/display" --native < "$out/outfits.txt" > "$out/outfits.bin"
python3 - "$out/outfits.bin" <<'PY'
import sys
from pathlib import Path
ram=Path(sys.argv[1]).read_bytes()
images=[ram[i:i+512] for i in range(0,len(ram),512)]
for poses in (images[::2],images[1::2]):
    assert len(poses)==len(set(poses))==16
print('PASS 16 solo and 16 table outfits on the 128x32 display')
PY
if [[ "${1:-}" == "--projection" ]]; then exit 0; fi
"$out/stage" "$app/Resources" "$out" |
    ffmpeg -nostdin -v error -f rawvideo -pixel_format bgra -video_size 1280x552 -framerate 60 -i - \
        -c:v ffv1 -level 3 -threads 3 "$out/mac.mkv"
"$out/display" "$out/display.csv" < "$out/packets.txt" > "$out/display.bin"
python3 Tests/pocketPreview.py "$out" | tee "$out/comparison.log"
