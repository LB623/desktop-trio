#!/bin/bash
# Exercise the app and LCD in-process. No USB or window is opened.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
app="$PWD/底下那仨.app/Contents"
out="$(python3 ../tools/offscreen_review.py work friends)"
echo "$out"
codesign --verify --strict --deep "$PWD/底下那仨.app"
src=()
for file in Player/*.swift; do
    case "$file" in
        Player/main.swift|Player/MacInputs.swift|Player/MediaState.swift) continue ;;
    esac
    src+=("$file")
done
shasum -a 256 "$app/MacOS/VisitLive" "${src[@]}" Pocket/*.swift Tests/{Surface,FriendChecks,FriendFilm}.swift \
    ../ESP32/src/*.{cpp,inc} ../ESP32/include/*.h ../ESP32/Tests/{Replay.cpp,VirtualBus.h} >"$out/inputs.sha256"
swiftc -swift-version 5 -O -j 5 -parse-as-library "${src[@]}" Pocket/{PocketWire,PocketScene}.swift \
    Tests/{Surface,FriendChecks,FriendFilm}.swift -o "$out/film"
clang++ -std=c++11 -Wall -Wextra -Werror -pedantic -O2 -I../ESP32/include \
    ../ESP32/src/{Link,Render}.cpp ../ESP32/Tests/Replay.cpp -o "$out/lcd"
"$out/film" "$app/Resources" "$out" --check 2>&1 | tee "$out/checks.log"
"$out/lcd" --native <"$out/rosters.txt" >"$out/rosters.bin"
python3 - "$out/rosters.bin" <<'CHECK'
import sys
from pathlib import Path
data=Path(sys.argv[1]).read_bytes()
assert len(data)==67*512
frames={data[i:i+512] for i in range(0,len(data),512)}
assert len(frames)==67 and bytes(512) not in frames
print("PASS 67 distinct nonempty LCD frames")
CHECK
if [[ "${1:-}" == "--check" ]]; then exit 0; fi
"$out/film" "$app/Resources" "$out" 2>"$out/film.log" |
    ffmpeg -nostdin -v error -f rawvideo -pixel_format bgra -video_size 1280x552 -framerate 60 -i - \
      -filter_complex_threads 2 -filter_complex "[0:v]split[raw][pm];[pm]$(python3 Tests/alpha.py)split[a][b];color=c=0xFAEFD9:s=1280x552:r=60[light];color=c=0x272D45:s=1280x552:r=60[dark];[light][a]overlay=shortest=1:alpha=premultiplied:format=rgb[lo];[dark][b]overlay=shortest=1:alpha=premultiplied:format=rgb[hi];[lo][hi]vstack,format=yuv420p,split[normal][repeat];[repeat]setpts=2*N,fps=60:round=up[slow]" \
      -map '[raw]' -c:v ffv1 -level 3 -pix_fmt bgra -threads 3 "$out/mac.mkv" \
      -map '[normal]' -threads 3 -c:v libx264 -crf 13 -preset veryfast -movflags +faststart "$out/normal.mp4" \
      -map '[slow]' -threads 3 -c:v libx264 -crf 13 -preset veryfast -movflags +faststart "$out/slow.mp4" || { tail -12 "$out/film.log";exit 1; }
cat "$out/film.log"
"$out/lcd" "$out/display.csv" <"$out/packets.txt" >"$out/display.bin"
shasum -a 256 -c "$out/inputs.sha256" >"$out/verified.log"
python3 Tests/friendPreview.py "$out" | tee "$out/preview.log"
