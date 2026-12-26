#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
out="$(python3 ../tools/offscreen_review.py work hatch)"
echo "$out"
RESULTS="$out" bash Tests/show.sh hatch-{dali,aliu,laojiao}{,half} | tee "$out/record.log"
studio="$(head -1 "$out/record.log")"
"$studio/test" "$PWD/底下那仨.app/Contents/Resources" hatchChecks | tee "$out/choices.log"
python3 Tests/hatchPreview.py "$out" | tee "$out/film.log"
