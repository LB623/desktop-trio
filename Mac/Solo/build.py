"""Build one offline companion from a Friends entry, without the worker banks."""
import argparse
import json
from pathlib import Path
import plistlib
import re
import shutil
import subprocess


mac = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('actor')
parser.add_argument('--resources', type=Path, default=mac/'Resources')
parser.add_argument('--output', type=Path, default=mac)
args = parser.parse_args()
role = args.actor
friends = args.resources/'Friends'
if not re.fullmatch('[a-z]+', role) or role not in json.loads((friends/'list.json').read_bytes()):
    parser.error('请选择 Friends/list.json 中的角色')
bank = friends/role
index = 'index.bin' if (bank/'index.bin').is_file() else 'index.json'
assets = ['tracks.json', index, 'poses.bin', 'pages.json']
version = json.loads((bank/'pages.json').read_bytes())['version']
if version == 4:
    assets.append('neighbors.bin')
elif version not in (2,7,8):
    parser.error('请先构建独立的 v2、v4、v7 或 v8 角色库')
name = json.loads((bank/'tracks.json').read_bytes())['name']
if not name or any(c in name for c in '/:\0'):
    parser.error('角色名不能用作应用名')
title = '底下那仨·'+name
app = args.output/(title+'.app')
if app.exists():
    parser.error('输出已存在，请选择新的目录')
contents = app/'Contents'
payload = contents/'Resources'
target = payload/'Friends'/role
target.mkdir(parents=True)
for asset in assets:
    shutil.copyfile(bank/asset, target/asset)
if (friends/'shadow.bits').is_file():
    shutil.copyfile(friends/'shadow.bits', target.parent/'shadow.bits')
(target.parent/'list.json').write_text(json.dumps([role]))
shutil.copyfile(args.resources/'AppIcon.icns', payload/'AppIcon.icns')
for asset in ('LICENSE', 'ARTWORK.md'):
    shutil.copyfile(mac.parent/asset, payload/asset)
if version in (7,8):
    ink = mac/'.build/Ink'
    (contents/'Frameworks').mkdir()
    shutil.copy2(ink/'libTrioInk.dylib', contents/'Frameworks')
    shutil.copyfile(ink/'LICENSE_SKIA', payload/'LICENSE_SKIA')
player = mac/'Player'
info = plistlib.loads((player/'Info.plist').read_bytes())
info.update(CFBundleIdentifier=info['CFBundleIdentifier']+'.solo.'+role,
            CFBundleDisplayName=title, CFBundleName=title, CFBundleExecutable='Solo')
(contents/'Info.plist').write_bytes(plistlib.dumps(info))
binary = contents/'MacOS/Solo'
binary.parent.mkdir()
sources = [player/(unit+'.swift') for unit in ('Frames', 'Placement', 'Friends', 'Personal', 'FriendPlane', 'FriendCanvas', 'Keepsakes', 'FriendWindows')]
subprocess.run(['xcrun', 'swiftc', '-D', 'TRIO_APPLICATION', '-D', 'TRIO_SOLO', '-parse-as-library', '-swift-version', '5', '-O',
                '-target', 'arm64-apple-macos13.0', *sources, mac/'Solo/main.swift', '-o', binary], check=True)
subprocess.run(['codesign', '--force', '--sign', '-', app], check=True)
subprocess.run(['codesign', '--verify', '--deep', '--strict', app], check=True)
print(app)
