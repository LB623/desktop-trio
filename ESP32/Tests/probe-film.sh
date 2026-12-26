#!/bin/bash
# No real USB paths. Use Python with Pillow, Clang and FFmpeg on a Mac.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ $# -gt 1 || ( $# == 1 && "$1" != "--standalone" ) ]]; then
    echo 'Usage: bash Tests/probe-film.sh [--standalone]' >&2; exit 2
fi
out="$(python3 ../tools/offscreen_review.py work usb-show)"
echo "$out"
source=Tests/BoardFilm.cpp
if [[ $# == 1 ]]; then source=Tests/Standalone.cpp; fi
shasum -a 256 tools/*.py src/*.{cpp,inc} include/*.h Tests/fakes/*.h Tests/VirtualBus.h "$source" \
    Tests/{ProbeChecks,ProbeFilm,ProbePreview}.py >"$out/inputs.sha256"
clang++ -std=c++11 -Wall -Wextra -Werror -pedantic -O2 -ITests/fakes -Iinclude \
    src/{main,Link,Render}.cpp "$source" -o "$out/board"
if [[ $# == 1 ]]; then
    "$out/board" >"$out/lcd.bin" 2>"$out/lcd.csv"
else
    python3 -B Tests/ProbeFilm.py "$out/board" "$out" | tee "$out/run.log"
fi
python3 -B Tests/ProbePreview.py "$out" | tee "$out/preview.log"
shasum -a 256 -c "$out/inputs.sha256"
