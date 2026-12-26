"""Exercise the public delta.py commands. Optionally add --release OLD.zip NEW.zip."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

TOOL = Path(__file__).resolve().parents[1] / 'delta.py'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def cli(action, old, source, target, fail=False):
    before = set(target.parent.iterdir())
    result = subprocess.run([sys.executable, '-B', TOOL, action, old, source, target],
                            capture_output=True, text=True)
    if fail:
        assert result.returncode != 0 and 'Traceback' not in result.stderr, result
        assert set(target.parent.iterdir()) == before, result
    else:
        assert result.returncode == 0 and sha(target) == result.stdout.split()[0], result


def identical(left, right):
    with left.open('rb') as a, right.open('rb') as b:
        while True:
            block = a.read(1024*1024)
            assert block == b.read(1024*1024)
            if not block:
                return


def roundtrip(work, name, old, new):
    patch = work / (name+'.dtpatch')
    second = work / (name+'-again.dtpatch')
    restored = work / (name+'-restored.zip')
    prior = [(sha(p), p.stat().st_mtime_ns) for p in (old, new)]
    cli('make', old, new, patch)
    cli('make', old, new, second)
    identical(patch, second)
    cli('apply', old, patch, restored)
    identical(new, restored)
    assert prior == [(sha(p), p.stat().st_mtime_ns) for p in (old, new)]
    with ZipFile(patch) as archive:
        assert archive.namelist() == ['manifest.json', 'data.bin']
        assert all(f.compress_type == ZIP_STORED for f in archive.infolist())
        doc = json.loads(archive.read('manifest.json'))
        assert [doc['old'], doc['new']] == [digest for digest, _ in prior]
        size = new.stat().st_size
        literals = archive.getinfo('data.bin').file_size
    n = patch.stat().st_size
    print(f'PASS {name} identical rebuild and repeat patch, {size-literals}/{size} reused, '
          f'{n} patch bytes, {100*(1-n/size):.3f}% saved, SHA-256 {sha(patch)}', flush=True)
    return patch


def samples(work):
    def bundle(name, entries, level=6):
        path = work / (name+'.zip')
        with ZipFile(path, 'x') as archive:
            for filename, data in entries:
                method = ZIP_STORED if filename.endswith('.bin') else ZIP_DEFLATED
                archive.writestr(ZipInfo('底下那仨.app/'+filename), data, method, level)
        path.chmod(0o444)
        return path

    assets = [('Resources/poses.bin', bytes(range(256))*16384),
              ('Resources/pages.json', b'[[4096, 1024, 256]]'*8192)]
    first = [('MacOS/Trio', b'build one')]+assets
    second = [('MacOS/Trio', b'build two')]+assets
    old, new = bundle('old', first), bundle('new', second)
    patch = roundtrip(work, 'program-only', old, new)
    assert patch.stat().st_size < new.stat().st_size / 100
    reordered = roundtrip(work, 'reordered', old, bundle('moved', first[::-1]))
    assert reordered.stat().st_size < 1024
    roundtrip(work, 'recompressed', old, bundle('new-deflate', first, 1))
    roundtrip(work, 'unchanged', old, old)

    bad = work / 'wrong.bin'
    target = work / 'never-created.zip'
    before = sha(old)
    cli('make', old, new, patch, fail=True)
    cli('apply', old, patch, old, fail=True)
    assert sha(old) == before
    cli('make', bad, new, target, fail=True)
    cli('apply', old, bad, target, fail=True)
    cli('apply', new, patch, target, fail=True)
    bad.write_bytes(old.read_bytes()[:-12])
    cli('make', old, bad, target, fail=True)
    broken = bytearray(old.read_bytes())
    broken[100000] ^= 1
    bad.write_bytes(broken)
    cli('make', bad, new, target, fail=True)
    cli('apply', bad, patch, target, fail=True)
    raw = patch.read_bytes()
    for data in (raw[:-1], raw[:50], raw+b'!', b'X'+raw[1:], raw[:-1]+bytes([raw[-1]^1])):
        bad.write_bytes(data)
        cli('apply', old, bad, target, fail=True)

    # Regenerate both CRCs and the outer digest to exercise the inner checks.
    with ZipFile(patch) as archive:
        doc = json.loads(archive.read('manifest.json'))
        body = archive.read('data.bin')
    for change in ({'new': '0'*64}, {'ops': [1, 1, -len(body)]}, {'ops': [False]},
                   {'ops': [-len(body)-1]}, {'version': 2}, {'ops': [999, -len(body)]}):
        with ZipFile(bad, 'w') as archive:
            archive.comment = bytes(64)
            archive.writestr('manifest.json', json.dumps(doc | change))
            archive.writestr('data.bin', body)
        prefix = bad.read_bytes()[:-64]
        bad.write_bytes(prefix+hashlib.sha256(prefix).hexdigest().encode())
        cli('apply', old, bad, target, fail=True)
    assert not target.exists() and sha(old) == before
    print('PASS missing, truncated, corrupt, wrong source, occupied output, invalid plan and target hash')


def program_only(work, previous, current):
    # Hold every asset and metadata file fixed. Use the actual two binaries
    # as inert data in ZIP fixtures with no .app root or executable bits.
    with ZipFile(previous) as old, ZipFile(current) as new:
        def fixture(name, code):
            path = work / name
            with ZipFile(path, 'x') as bundle:
                for info in new.infolist():
                    item = ZipInfo(info.filename.replace('.app/', '.bin/'))
                    item.compress_type = info.compress_type
                    source = code if '/Contents/MacOS/' in info.filename else new
                    with source.open(info.filename) as reader, bundle.open(item, 'w') as writer:
                        shutil.copyfileobj(reader, writer, 1024*1024)
            return path

        first = fixture('code-a.zip', old)
        second = fixture('code-b.zip', new)
    patch = roundtrip(work, 'same-assets', first, second)
    assert patch.stat().st_size < second.stat().st_size / 100


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('work', type=Path)
    parser.add_argument('--release', nargs=2, type=Path)
    args = parser.parse_args()
    root = args.work.resolve()
    if not __debug__ or not root.is_dir() or not any(p.parts[-2:] == ('Review', '过程') for p in root.parents):
        parser.error('Run without -O and provide an offscreen_review.py work directory')
    directory = Path(tempfile.mkdtemp(prefix='delta-', dir=root))
    samples(directory)
    if args.release:
        roundtrip(directory, 'release', *args.release)
        program_only(directory, *args.release)
