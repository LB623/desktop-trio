#!/bin/bash
# No application entry point or desktop input sources are built or run.
set -euo pipefail
cd "$(dirname "$0")/.."
work="$(python3 ../tools/offscreen_review.py work trio-signals)"
swiftc -j 6 -swift-version 5 -O -parse-as-library Player/{Rehearsal,DesktopEvents,Inbox}.swift \
    Tests/Signals.swift -o "$work/signals"
mkdir -p Review/过程
"$work/signals" "$work" 2>&1 | tee Review/过程/信号验收.txt
