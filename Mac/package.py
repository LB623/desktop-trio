"""Archive the signed app with UTF-8 names and stable timestamps and modes."""
import argparse
import hashlib
import plistlib
import shutil
import subprocess
import zipfile
from pathlib import Path


def package(app=None):
    base = Path(__file__).resolve().parent
    app = app or base/'底下那仨.app'
    meta = plistlib.loads((app/'Contents/Info.plist').read_bytes())
    binary = app/'Contents/MacOS'/meta['CFBundleExecutable']
    subprocess.run(['codesign','--verify','--deep','--strict',app],check=True)
    subprocess.run(['lipo','-verify_arch','arm64',binary],check=True)
    version = meta['CFBundleShortVersionString']
    edition = meta['CFBundleIdentifier'].partition('.solo.')[2]
    suffix = f'-{edition}' if edition else ''
    output = base.parent/'dist'/f'desktop-trio-{version}{suffix}-macOS-arm64.zip'
    output.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(output,'x') as archive:
        for source in sorted(app.rglob('*')):
            if source.is_symlink():
                raise ValueError(f'Unexpected link in bundle: {source.name}')
            if not source.is_file() or source.name == '.DS_Store':
                continue
            info = zipfile.ZipInfo(source.relative_to(app.parent).as_posix())
            framework = source.parent == app/'Contents/Frameworks' and source.suffix == '.dylib'
            info.external_attr = (0o100755 if source == binary or framework else 0o100644) << 16
            # Sprite pages already use Brotli. Running DEFLATE over them
            # again wastes time on almost the entire archive.
            if source.name != 'poses.bin':
                info.compress_type = zipfile.ZIP_DEFLATED
            with source.open('rb') as reader, archive.open(info,'w') as writer:
                shutil.copyfileobj(reader,writer,1024*1024)
    with output.open('rb') as stream:
        print(hashlib.file_digest(stream,'sha256').hexdigest(),output.name)
    print(output.stat().st_size,'bytes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", type=Path, nargs="?")
    package(parser.parse_args().app)
