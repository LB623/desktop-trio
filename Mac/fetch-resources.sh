#!/bin/bash
set -euo pipefail

mac="$(cd "$(dirname "$0")" && pwd)"
file="desktop-trio-1.13-macOS-arm64.zip"
url="https://github.com/LB623/desktop-trio/releases/download/v1.13/$file"
expected="d8f9f3d3abef51ec32bc423ee6b27131cadf26985d5ad18c719a22c59836d134"
archive="${1:-$mac/.build/$file}"
if [[ -e "$mac/Resources" || -L "$mac/Resources" ]]; then
    echo "Mac/Resources 已存在。请先移走要保留的资源目录，再重新导入。" >&2
    exit 1
fi
mkdir -p "$mac/.build"
if [[ $# == 0 && ! -f "$archive" ]]; then
    curl --fail --location --retry 3 --continue-at - --output "$archive.part" "$url"
    mv "$archive.part" "$archive"
fi
actual="$(shasum -a 256 < "$archive")"
if [[ "${actual%% *}" != "$expected" ]]; then
    echo "安装包 SHA-256 不匹配，未导入资源。" >&2
    exit 1
fi
stage="$(mktemp -d "$mac/.build/assets.XXXXXXXX")"
/usr/bin/tar -xf "$archive" -C "$stage" --strip-components 3 '*/Contents/Resources/*'
test -s "$stage/roster.json"
mv "$stage" "$mac/Resources"
echo "已校验安装包，应用素材已导入 Mac/Resources"
