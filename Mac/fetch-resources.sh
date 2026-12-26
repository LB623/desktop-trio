#!/bin/bash
# Historical entry point. A clean checkout now contains all drawing sources.
set -euo pipefail
mac="$(cd "$(dirname "$0")" && pwd)"
if [[ $# -gt 1 ]]; then echo "用法：bash Mac/fetch-resources.sh [本地 1.13 安装包]" >&2; exit 2; fi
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
if [[ ! -x Art/.venv/bin/python ]]; then
    python3.11 -m venv Art/.venv
fi
py=Art/.venv/bin/python
"$py" -m pip install --disable-pip-version-check -r Art/requirements.txt
if [[ $# == 0 ]]; then
    "$py" Art/render.py
else
    for skin in dali night aliu laojiao props; do
        "$py" Art/hatch.py "$skin"
    done
fi
"$py" Art/compact.py
echo "Mac/Resources 已就绪"
