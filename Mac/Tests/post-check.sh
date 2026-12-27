#!/bin/bash
# Supply a separate, unchanged v1.50 ESP32 source tree as argument one.
set -euo pipefail
legacy="$(cd "${1:?Pass the v1.50 ESP32 directory}" && pwd)"
cd "$(dirname "$0")/.."
board=../ESP32
if [[ -d ESP32 ]]; then board=ESP32; fi
board="$(cd "${2:-$board}" && pwd)"
app="$PWD/底下那仨.app/Contents"
out="$(python3 ../tools/offscreen_review.py work post-check)"
echo "$out"
codesign --verify --strict --deep "$PWD/底下那仨.app"
src=()
for file in "$PWD"/Player/*.swift; do
    case "$file" in
        */main.swift|*/MacInputs.swift|*/MediaState.swift) continue ;;
    esac
    src+=("$file")
done
src+=("$PWD"/Pocket/{PocketWire,PocketScene}.swift "$PWD"/Tests/{Surface,PostChecks}.swift)
shasum -a 256 "$app/MacOS/VisitLive" "$app"/Resources/Friends/*.{json,png} \
    "$app"/Resources/Friends/*/*.{json,bin} "${src[@]}" "$PWD"/Tests/post-check.sh \
    "$board"/{src/{Link.cpp,Render.cpp,Friends.inc},include/*.h,Tests/{VirtualBus.h,Replay.cpp,FriendMargins.cpp}} \
    "$legacy"/{src/{Link.cpp,Render.cpp,Friends.inc},include/*.h,Tests/{VirtualBus.h,Replay.cpp,FriendMargins.cpp}} >"$out/inputs.sha256"
(
    cd "$out"
    export TMPDIR=.
    swiftc -j 1 -O -parse-as-library -swift-version 5 -module-cache-path cache "${src[@]}" -o post-check
    ./post-check "$app/Resources" "$out"
    for version in 150 160; do
        tree="$board"
        if [[ "$version" == 150 ]]; then tree="$legacy"; fi
        flags=(-std=c++11 -O2 -Wall -Wextra -Werror -pedantic -I"$tree/include")
        clang++ "${flags[@]}" "$tree"/Tests/FriendMargins.cpp -o "margins-$version"
        "./margins-$version"
        clang++ "${flags[@]}" "$tree"/src/{Link,Render}.cpp "$tree"/Tests/Replay.cpp -o "lcd-$version"
        "./lcd-$version" --native <native.txt >"native-$version.bin"
        "./lcd-$version" "disconnect-$version.csv" <reconnect.txt >"disconnect-$version.bin"
    done
    python3 -B - <<'PY'
import csv
from pathlib import Path

rows=list(csv.DictReader(open("frames.tsv"),delimiter="\t"))
old=Path("native-150.bin").read_bytes()
new=Path("native-160.bin").read_bytes()
assert len(old)==len(new)==len(rows)*512
legacy=custom=0
single={}
for i,row in enumerate(rows):
    left=old[i*512:(i+1)*512]
    right=new[i*512:(i+1)*512]
    assert any(left) and any(right) and i==int(row["frame"])
    if {"252","253"}.isdisjoint(row["ids"].split(",")):
        assert left==right,(row["case"],i)
        legacy+=1
    else:
        assert left!=right,(row["case"],i)
        custom+=1
    if row["case"].startswith("single-"):
        single[int(row["ids"])]=(left,right)
for new_id in (252,253):
    assert single[new_id][0]==single[new_id+2][0]
    assert single[new_id][1]!=single[new_id+2][1]
for version in (150,160):
    events=list(csv.DictReader(open(f"disconnect-{version}.csv")))
    assert len(events)==310 and int(events[50]["count"])==6
    assert int(events[180]["ink"])==0 and int(events[-1]["count"])==1
    assert int(events[-1]["ink"])>0
print("PASS",legacy,"unchanged LCD frames,",custom,"new art frames and two legacy silhouettes, 6→0→1 seats")
PY
) 2>&1 | tee "$out/results.log"
codesign --verify --strict --deep "$PWD/底下那仨.app"
shasum -a 256 -c "$out/inputs.sha256" >"$out/verified.log"
