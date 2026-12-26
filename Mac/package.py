"""Archive the signed app with UTF-8 names and stable timestamps and modes."""
import hashlib
import plistlib
import shutil
import subprocess
import zipfile
from pathlib import Path


def package():
    base = Path(__file__).resolve().parent
    app = base/'底下那仨.app'
    meta = plistlib.loads((app/'Contents/Info.plist').read_bytes())
    binary = app/'Contents/MacOS'/meta['CFBundleExecutable']
    subprocess.run(['codesign','--verify','--deep','--strict',app],check=True)
    subprocess.run(['lipo','-verify_arch','arm64',binary],check=True)
    version = meta['CFBundleShortVersionString']
    output = base.parent/'dist'/f'desktop-trio-{version}-macOS-arm64.zip'
    output.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(output,'x') as archive:
        for source in sorted(app.rglob('*')):
            if source.is_symlink():
                raise ValueError(f'Unexpected link in bundle: {source.name}')
            if not source.is_file() or source.name == '.DS_Store':
                continue
            info = zipfile.ZipInfo(source.relative_to(base).as_posix())
            info.external_attr = (0o100755 if source == binary else 0o100644) << 16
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
    package()
