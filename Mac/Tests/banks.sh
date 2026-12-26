#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
work="$(python3 ../tools/offscreen_review.py work banks)"
swiftc -O -parse-as-library -swift-version 5 Player/Frames.swift Tests/BankChecks.swift -o "$work/check"
"$work/check" "${1:-Art/Generated}" "${2:-底下那仨.app/Contents/Resources}" | tee "$work/comparison.log"
