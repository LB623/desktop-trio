#!/bin/bash
set -eu

src="$(cd "$(dirname "$0")" && pwd)"
assets="${1:-$src/../Resources}"
app="${2:-$src/../底下那仨.app}"
contents="$app/Contents"

ready() {
    test -s "$1" && return 0
    # Release builds store the two costumes in the first bank. Only
    # the secondary lane can have an empty poses.bin placeholder.
    local header="${1%/*}/pages.json"
    [[ "$1" == */poses.bin && -f "$1" && -s "$header" ]] &&
        [[ "$(plutil -extract version raw -o - "$header")" == [345] &&
           "$(plutil -extract lane raw -o - "$header")" == 1 ]]
}

for file in Moments/{dali,night,aliu,laojiao}/{type,cinema,cell,heat,coffee}/{tracks.json,poses.bin,timing.json,index.json,Pickup/tracks.json,Pickup/poses.bin,Pickup/index.json} Visits/{dali,night,aliu,laojiao}/{send,catch,reply}/{tracks.json,socket.json,poses.bin,Pickup/tracks.json} Visits/air/{tracks.json,poses.bin} Toys/{dali,night,aliu,laojiao}/Pickup/{tracks.json,index.json,poses.bin} Dreams/tracks.json Toys/dali/tracks.json Toys/night/tracks.json Toys/aliu/tracks.json Toys/laojiao/tracks.json Events/dali/tracks.json Events/night/tracks.json Events/aliu/tracks.json Events/laojiao/tracks.json Events/props/tracks.json roster.json Props/crate.png Props/sleep.png Show/props/tracks.json Show/aliu/height.json Show/laojiao/poses.bin Characters/aliu/character.json Characters/laojiao/character.json; do
    if ! ready "$assets/$file"; then
        echo "缺少资源 $assets/$file" >&2
        exit 1
    fi
done

for file in Hatch/{dali,night,aliu,laojiao,props}/{tracks.json,poses.bin,index.json} \
    Lantern/air/{tracks.json,poses.bin,index.json} \
    Lantern/{dali,night}/{catch,reply}/{tracks.json,timing.json,socket.json,poses.bin,index.json,Pickup/tracks.json,Pickup/poses.bin,Pickup/index.json} \
    Lantern/{xiaoman,star}/{send,reply}/{tracks.json,timing.json,socket.json,poses.bin,index.json,Pickup/tracks.json,Pickup/poses.bin,Pickup/index.json} \
    Characters/xiaoman/Skins/{classic,night}/{scene.json,anchors.json,hit.bin,index.json,poses.bin} \
    Characters/xiaoman/{character,behavior}.json \
    {Toys/{xiaoman,star},Moments/{xiaoman,star}/{type,cinema,cell,heat,coffee}}/{tracks.json,timing.json,poses.bin,index.json,Pickup/tracks.json,Pickup/poses.bin,Pickup/index.json}; do
    ready "$assets/$file" || { echo "缺少资源 $assets/$file" >&2; exit 1; }
done
for file in Characters/{aliu,laojiao}/Skins/night/{scene.json,anchors.json,hit.bin,index.json,poses.bin} \
    {Events,Show,Hatch}/{indigo,ember}/{tracks.json,poses.bin,index.json} \
    {Toys/{indigo,ember},Moments/{indigo,ember}/{type,cinema,cell,heat,coffee},Visits/{indigo,ember}/{send,catch,reply}}/{tracks.json,poses.bin,index.json,Pickup/tracks.json,Pickup/poses.bin,Pickup/index.json} \
    Visits/{indigo,ember}/{send,catch,reply}/socket.json; do
    ready "$assets/$file" || { echo "缺少资源 $assets/$file" >&2; exit 1; }
done
if [[ ! -s "$assets/Friends/list.json" ]]; then
    echo "缺少窗边朋友，请先运行 Mac/fetch-resources.sh" >&2
    exit 1
fi
for friend in "$assets"/Friends/*/; do
    for file in tracks.json index.json poses.bin; do
        test -s "$friend$file" || { echo "缺少资源 $friend$file" >&2; exit 1; }
    done
    if [[ -s "${friend}pages.json" && "$(plutil -extract version raw -o - "${friend}pages.json")" == 4 && ! -s "${friend}neighbors.bin" ]]; then
        echo "缺少角色色表 ${friend}neighbors.bin" >&2
        exit 1
    fi
done
for person in "$assets"/Characters/*; do
    header="$person/Skins/classic/pages.json"
    if [[ -s "$header" && "$(plutil -extract version raw -o - "$header")" == 4 && ! -s "$person/neighbors.bin" ]]; then
        echo "缺少角色色表 $person/neighbors.bin" >&2
        exit 1
    fi
done
if ! test -s "$assets/AppIcon.icns"; then
    echo "缺少应用图标，请在 Mac 目录运行 Art/.venv/bin/python Art/icon.py Resources/AppIcon.icns" >&2
    exit 1
fi
mkdir -p "$contents/MacOS" "$contents/Resources"
xcrun swiftc -parse-as-library -swift-version 5 -O -target "$(uname -m)-apple-macos13.0" \
    "$src"/*.swift "$src"/../Pocket/*.swift -o "$contents/MacOS/VisitLive"
rsync -a --exclude='.packed' --exclude='.DS_Store' --exclude='*/Skins/*/*.png' "$assets/" "$contents/Resources/"
cp "$src/../../LICENSE" "$src/../../ARTWORK.md" "$contents/Resources/"
cat >"$contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>CFBundleDisplayName</key><string>底下那仨</string>
    <key>CFBundleName</key><string>底下那仨</string>
    <key>CFBundleIdentifier</key><string>local.dixianasa.workmates</string>
    <key>CFBundleExecutable</key><string>VisitLive</string>
    <key>CFBundleIconFile</key><string>AppIcon.icns</string>
    <key>CFBundlePackageType</key><string>APPL</string>
    <key>CFBundleVersion</key><string>28</string>
    <key>CFBundleShortVersionString</key><string>1.28</string>
    <key>LSMinimumSystemVersion</key><string>13.0</string>
    <key>LSUIElement</key><true/>
    <key>NSHighResolutionCapable</key><true/>
</dict>
</plist>
PLIST
plutil -lint "$contents/Info.plist"
codesign --force --sign - "$app"
codesign --verify --strict "$app"
echo "$app"
