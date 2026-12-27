#!/bin/bash
# Historical entry point. A clean checkout now contains all drawing sources.
set -euo pipefail
mac="$(cd "$(dirname "$0")" && pwd)"
if [[ $# -gt 1 || ( "${1:-}" == -* && "${1:-}" != --release ) ]]; then
    echo "用法：bash Mac/fetch-resources.sh [--release | 本地 1.13 安装包]" >&2
    exit 2
fi
release=false
if [[ "${1:-}" == --release ]]; then
    release=true
    shift
fi
if [[ $# == 1 ]]; then
    expected=d8f9f3d3abef51ec32bc423ee6b27131cadf26985d5ad18c719a22c59836d134
    actual="$(shasum -a 256 < "$1")"
    [[ "${actual%% *}" == "$expected" ]] || { echo "1.13 安装包校验失败" >&2; exit 1; }
    if [[ -e "$mac/Art/Generated" || -L "$mac/Art/Generated" ]]; then
        echo "已有绘制结果，保留原目录。可直接执行 Art/compact.py。" >&2
        exit 1
    fi
    mkdir -p "$mac/.build"
    stage="$(mktemp -d "$mac/.build/assets.XXXXXXXX")"
    /usr/bin/tar -xf "$1" -C "$stage" --strip-components 3 '*/Contents/Resources/*'
    test -s "$stage/roster.json"
    mv "$stage" "$mac/Art/Generated"
fi
cd "$mac"
if [[ "$release" == true ]]; then
    if [[ -e Resources || -L Resources ]]; then
        echo "保留现有 Mac/Resources。正式发布请在干净目录构建，或用 Art/pictures.py 指定空目录。" >&2
        exit 1
    fi
    bash Ink/build.sh
    export TRIO_PICTURES=1
fi
if [[ ! -x Art/.venv/bin/python ]]; then
    python3.11 -m venv Art/.venv
fi
py=Art/.venv/bin/python
"$py" -m pip install --disable-pip-version-check -r Art/requirements.txt
if [[ $# == 0 ]]; then
    "$py" Art/render.py
else
    "$py" Art/render.py --from-1.13
fi
if [[ "$release" == true ]]; then
    "$py" Art/pictures.py
else
    "$py" Art/compact.py
fi
"$py" Art/icon.py Resources/AppIcon.icns
# Store only the tie decisions at the edges of the 2× contact shadows.
mkdir -p .build
xcrun swiftc -O -parse-as-library Tests/ShadowCalibration.swift -o .build/shadow-calibration
.build/shadow-calibration Resources/Friends/shadow.bits
xcrun swiftc -O -parse-as-library Tests/Surface.swift Tests/ActorCalibration.swift -o .build/actor-calibration
.build/actor-calibration Resources/SceneSampling.bin
echo "Mac/Resources 已就绪"
