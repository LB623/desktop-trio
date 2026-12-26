#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
work="$(python3 ../tools/offscreen_review.py work banks)"
original="${1:-Art/Generated}"
release="${2:-底下那仨.app/Contents/Resources}"
python=python3
if [[ -x Art/.venv/bin/python ]]; then python=Art/.venv/bin/python; fi
swiftc -O -parse-as-library -swift-version 5 Player/Frames.swift Tests/BankChecks.swift -o "$work/check"
{
    "$python" -B Tests/cache.py "$work"
    "$work/check" --cache "$work"
    "$work/check" "$original" "$release"
    "$python" -B Tests/bank.py "$original" "$release"
} | tee "$work/comparison.log"
