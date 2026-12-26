#!/bin/bash
# No real USB paths. Use Python with Pillow, Clang and FFmpeg on a Mac.
set -euo pipefail
cd "$(dirname "$0")/.."
out="$(python3 ../tools/offscreen_review.py work usb-show)"
echo "$out"
clang++ -std=c++11 -Wall -Wextra -Werror -pedantic -O2 -ITests/fakes -Iinclude \
    src/{main,Link,Render}.cpp Tests/BoardFilm.cpp -o "$out/board"
shasum -a 256 tools/*.py src/*.cpp include/*.h Tests/{BoardFilm.cpp,ProbeChecks.py,ProbeFilm.py,ProbePreview.py} >"$out/inputs.sha256"
python3 -B Tests/ProbeFilm.py "$out/board" "$out" | tee "$out/run.log"
python3 -B Tests/ProbePreview.py "$out" | tee "$out/preview.log"
shasum -a 256 -c "$out/inputs.sha256"
