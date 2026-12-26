#!/bin/bash
# Default run exceeds one hour. For a short real-time check pass 60.
set -euo pipefail
cd "$(dirname "$0")/.."
seconds="${1:-3660}"
[[ "$seconds" =~ ^[1-9][0-9]*$ && "$seconds" -ge 60 && "$seconds" -le 86400 ]] || {
    echo "usage: bash Tests/soak.sh [seconds, 60..86400]" >&2
    exit 2
}
work="$(python3 ../tools/offscreen_review.py work soak)"
echo "$work"
shasum -a 256 src/*.{cpp,inc} include/*.h Tests/fakes/*.h Tests/VirtualBus.h \
    Tests/soak.sh Tests/Soak.{h,cpp,swift} ../Mac/Pocket/{PocketWire,PocketPort}.swift \
    > "$work/sources.sha256"
# Keep compiler intermediates under the run, using a short relative path.
export TMPDIR="${work#"$PWD"/}"
for file in src/main.cpp src/Link.cpp src/Render.cpp Tests/Soak.cpp; do
    clang++ -std=c++11 -Wall -Wextra -Werror -pedantic -O2 -ITests/fakes -Iinclude \
        -c "$file" -o "$work/$(basename "$file" .cpp).o"
done
swiftc -swift-version 5 -O -parse-as-library -module-cache-path "$work/cache" \
    -import-objc-header Tests/Soak.h ../Mac/Pocket/{PocketWire,PocketPort}.swift \
    Tests/Soak.swift "$work"/*.o -lc++ -o "$work/soak"
shasum -a 256 -c "$work/sources.sha256" > "$work/build.log"
(
    cd "$work"
    export TMPDIR=.
    shasum -a 256 soak > program.sha256
    ./soak "$seconds"
) 2>&1 | tee "$work/results.log"
shasum -a 256 -c "$work/sources.sha256" > "$work/verified.log"
