#!/bin/bash
# Offline SKRenderer and the LCD driver. No port or desktop is opened.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
board="${1:-../ESP32}"
app="$PWD/底下那仨.app/Contents"
out="$(python3 ../tools/offscreen_review.py work post)"
echo "$out"
codesign --verify --strict --deep "$PWD/底下那仨.app"
src=()
for file in Player/*.swift; do
    case "$file" in
        Player/main.swift|Player/MacInputs.swift|Player/MediaState.swift) continue ;;
    esac
    src+=("$file")
done
src+=(Pocket/{PocketWire,PocketScene}.swift Tests/{Surface,FriendChecks,PostFilm}.swift)
cpp=("$board"/src/{Link,Render}.cpp "$board"/Tests/Replay.cpp)
shasum -a 256 "$app/MacOS/VisitLive" "${src[@]}" "${cpp[@]}" "$board"/src/Friends.inc \
    "$board"/include/*.h "$board"/Tests/VirtualBus.h Tests/{post.sh,alpha.py} \
    "$app"/Resources/Friends/*.{png,json} "$app"/Resources/Friends/*/*.{json,bin} >"$out/inputs.sha256"
swiftc -swift-version 5 -O -whole-module-optimization -j 1 -parse-as-library "${src[@]}" -o "$out/post"
clang++ -std=c++11 -Wall -Wextra -Werror -pedantic -O2 -I"$board/include" "${cpp[@]}" -o "$out/lcd"
"$out/post" "$app/Resources" "$out" 2>"$out/film.log" |
    ffmpeg -nostdin -v error -f rawvideo -pixel_format bgra -video_size 1280x552 -framerate 60 -i - \
      -filter_complex_threads 2 -filter_complex "[0:v]split[raw][pm];[pm]$(python3 Tests/alpha.py)split[a][b];color=c=0xFAEFD9:s=1280x552:r=60[light];color=c=0x272D45:s=1280x552:r=60[dark];[light][a]overlay=shortest=1:alpha=premultiplied:format=rgb[lo];[dark][b]overlay=shortest=1:alpha=premultiplied:format=rgb[hi];[lo][hi]vstack,format=yuv420p,split[normal][repeat];[repeat]setpts=2*N,fps=60:round=up[slow]" \
      -map '[raw]' -c:v ffv1 -level 3 -pix_fmt bgra -threads 2 "$out/mac.mkv" \
      -map '[normal]' -threads 2 -c:v libx264 -crf 13 -preset veryfast -movflags +faststart "$out/normal.mp4" \
      -map '[slow]' -threads 2 -c:v libx264 -crf 13 -preset veryfast -movflags +faststart "$out/slow.mp4" || { tail -12 "$out/film.log";exit 1; }
cat "$out/film.log"
"$out/lcd" "$out/display.csv" --continuous <"$out/packets.txt" >"$out/display.bin"
shasum -a 256 -c "$out/inputs.sha256" >"$out/verified.log"

Art/.venv/bin/python -B Tests/giftPreview.py "$out" --post | tee "$out/preview.log"
