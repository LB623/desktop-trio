#!/bin/bash
# Record the release film from the current app and native LCD renderer.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
out="$(python3 ../tools/offscreen_review.py work scenes)"
echo "$out"
unset RESULTS
codesign --verify --deep --strict 底下那仨.app
RESULTS="$out/desk" bash Tests/deskfilm.sh typing drag guest | tee "$out/desk.log"
RESULTS="$out/visits" bash Tests/visits.sh intercept intercepthalf relay relayhalf \
    night-intercept night-intercepthalf night-relay night-relayhalf | tee "$out/visits.log"
args=("$out/desk" "$out/visits")
for name in hatch pocket sparks crew lantern; do
    set --
    if [[ "$name" == crew ]]; then set -- --outfits; fi
    bash "Tests/$name.sh" "$@" | tee "$out/$name.log"
    args+=("$(head -1 "$out/$name.log")")
done
python3 Tests/releasePreview.py "${args[@]}" | tee "$out/tour.log"
