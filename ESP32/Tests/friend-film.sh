#!/bin/bash
# Feed Mac/Tests/friends.sh's captured packets to the actual firmware loop.
# Uses the Mac art Python environment (Pillow), Clang and FFmpeg. No serial I/O.
set -euo pipefail
if [[ $# != 1 ]]; then echo 'Usage: bash Tests/friend-film.sh MAC_FRIENDS_WORK' >&2; exit 2; fi
capture="$(cd "$1" && pwd)"
cd "$(dirname "$0")/.."
out="$(python3 ../tools/offscreen_review.py work friend-film)"
echo "$out"
export TMPDIR="$out" CLANG_MODULE_CACHE_PATH="$out/modules"
mkdir "$out/origin"
cp "$capture"/{packets.txt,friends.csv,inputs.sha256} "$out/origin/"
shasum -a 256 src/*.{cpp,inc} include/*.h Tests/fakes/*.h Tests/VirtualBus.h \
    Tests/{FriendReplay.cpp,FriendPreview.py,friend-film.sh} "$out"/origin/* >"$out/inputs.sha256"
clang++ -std=c++11 -Wall -Wextra -Werror -pedantic -O2 -ITests/fakes -Iinclude \
    src/{Link,Render}.cpp Tests/FriendReplay.cpp -o "$out/board"
"$out/board" <"$out/origin/packets.txt" >"$out/lcd.bin" 2>"$out/lcd.csv"
python3 -B Tests/FriendPreview.py "$out" | tee "$out/preview.log"
shasum -a 256 -c "$out/inputs.sha256" >"$out/verified.log"
