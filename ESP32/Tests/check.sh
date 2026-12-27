#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
work="$(python3 ../tools/offscreen_review.py work serial)"
echo "$work"
clang++ -std=c++11 -Wall -Wextra -Werror -pedantic -O2 -Iinclude \
    src/Link.cpp src/Render.cpp Tests/ReceiverChecks.cpp -o "$work/board"
clang++ -std=c++11 -Wall -Wextra -Werror -pedantic -O2 -ITests/fakes -Iinclude \
    src/main.cpp src/Link.cpp src/Render.cpp Tests/BoardLoop.cpp -o "$work/boardloop"
clang++ -std=c++11 -Wall -Wextra -Werror -pedantic -O2 -Iinclude \
    src/Link.cpp src/Render.cpp Tests/Replay.cpp -o "$work/probe-replay"
clang++ -std=c++11 -Wall -Wextra -Werror -pedantic -O2 -Iinclude \
    Tests/FriendMargins.cpp -o "$work/friend-margins"
swiftc -swift-version 5 -O -parse-as-library ../Mac/Pocket/{PocketWire,PocketPort}.swift Tests/WireChecks.swift -o "$work/mac"
clang++ -std=c++11 -Wall -Wextra -Werror -pedantic -O2 -ITests/fakes -Iinclude \
    -DPOCKET_RGB_PINS=100,101,102 -DPOCKET_RGB_INVERT=0 -DPOCKET_LIGHT_PIN=103 \
    -DPOCKET_LIGHT_DARK=50 -DPOCKET_LIGHT_BRIGHT=160 \
    src/main.cpp src/Link.cpp src/Render.cpp Tests/LightBoard.cpp -o "$work/light-board"
clang++ -std=c++11 -Wall -Wextra -Werror -pedantic -O2 -ITests/fakes -Iinclude \
    -DPOCKET_PORTRAIT_TEST src/main.cpp src/Link.cpp src/Render.cpp Tests/LightBoard.cpp -o "$work/portrait-board"
swiftc -swift-version 5 -O -parse-as-library ../Mac/Pocket/{PocketWire,PocketPort}.swift Tests/LightPort.swift -o "$work/light-port"
{
    "$work/boardloop"
    "$work/friend-margins"
    "$work/board" hello | "$work/mac" | "$work/board"
    python3 Tests/port.py "$work/mac"
    python3 -B Tests/ProbeChecks.py "$work/probe-replay"
    python3 -B Tests/VirtualChecks.py "$work"
    python3 -B Tests/LightChecks.py "$work"
    python3 -B Tests/PortraitChecks.py "$work"
    python3 -B Tests/FlashChecks.py "$work"
    if [[ -x .venv/bin/python && -d .pio-core/packages/tool-esptoolpy ]]; then
        .venv/bin/python -B Tests/FlashChecks.py "$work" --esptool .pio-core/packages/tool-esptoolpy
    fi
} | tee "$work/results.log"
