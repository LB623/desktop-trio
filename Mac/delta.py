"""Rebuild an exact release ZIP using unchanged raw records from an older ZIP."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import tempfile
from zipfile import BadZipFile, ZIP_STORED, ZipFile, ZipInfo
import zlib

MANIFEST = 'manifest.json'
DATA = 'data.bin'
LIMIT = 1024 * 1024


def sha256(stream):
    stream.seek(0)
    return hashlib.file_digest(stream, 'sha256').hexdigest()


def records(stream):
    # Include any preamble and the entire central directory as separate spans.
    # Nothing is extracted or recompressed, including metadata and signatures.
    size = stream.seek(0, os.SEEK_END)
    with ZipFile(stream) as archive:
        if archive.testzip() is not None:
            raise ValueError('ZIP 成员校验失败')
        cuts = {0, archive.start_dir, size}
        cuts.update(info.header_offset for info in archive.infolist())
    cuts = sorted(cuts)
    if cuts[0] != 0 or cuts[-1] != size:
        raise ValueError('ZIP 成员位置错误')
    return [(a, b-a) for a, b in zip(cuts, cuts[1:])]


def transfer(stream, length, write):
    while length:
        data = stream.read(min(length, LIMIT))
        if not data:
            raise ValueError('输入不完整')
        write(data)
        length -= len(data)


def patch_digest(stream):
    # The last 64 bytes are a ZIP comment covering everything before it,
    # including headers and offsets which ZIP's member CRCs do not protect.
    length = stream.seek(0, os.SEEK_END) - 64
    if length <= 0:
        raise ValueError('补丁不完整')
    stream.seek(0)
    digest = hashlib.sha256()
    transfer(stream, length, digest.update)
    return digest.hexdigest().encode()


def fingerprints(stream):
    for offset, size in records(stream):
        stream.seek(offset)
        digest = hashlib.sha256()
        transfer(stream, size, digest.update)
        yield digest.digest(), (offset, size)


def make(old, new, output):
    # Positive or zero means an old record index. Negative means that many
    # literal bytes from data.bin. Each old record can be consumed only once.
    available = {key: i for i, (key, _) in enumerate(fingerprints(old))}
    ops, fresh = [], []
    for key, span in fingerprints(new):
        index = available.pop(key, None)
        if index is None:
            fresh.append(span)
            ops.append(-span[1])
        else:
            ops.append(index)
    manifest = json.dumps(dict(version=1, old=sha256(old), new=sha256(new), ops=ops),
                          separators=(',', ':')).encode()
    if len(manifest) > LIMIT:
        raise ValueError('补丁清单过大')
    with ZipFile(output, 'w') as patch:
        patch.comment = bytes(64)
        patch.writestr(ZipInfo(MANIFEST), manifest)
        info = ZipInfo(DATA)
        info.file_size = sum(size for _, size in fresh)
        with patch.open(info, 'w') as data:
            for offset, size in fresh:
                new.seek(offset)
                transfer(new, size, data.write)
    output.write(patch_digest(output))
    return sha256(output)


def apply(old, source, output):
    if patch_digest(source) != source.read(64):
        raise ValueError('补丁 SHA-256 不匹配，请重新下载')
    with ZipFile(source) as patch:
        files = patch.infolist()
        if (patch.namelist() != [MANIFEST, DATA] or files[0].file_size > LIMIT
                or any(f.compress_type != ZIP_STORED or f.compress_size != f.file_size for f in files)):
            raise ValueError('补丁结构错误')
        doc = json.loads(patch.read(MANIFEST))
        if (not isinstance(doc, dict) or doc.get('version') != 1
                or not isinstance(doc.get('ops'), list) or any(type(n) is not int for n in doc['ops'])
                or sum(-n for n in doc['ops'] if n < 0) != files[1].file_size):
            raise ValueError('补丁清单错误')
        if sha256(old) != doc.get('old'):
            raise ValueError('旧版 ZIP 的 SHA-256 不匹配，请使用指定版本的原始发布包')
        available = dict(enumerate(records(old)))
        with patch.open(DATA) as data:
            for op in doc['ops']:
                if op < 0:
                    transfer(data, -op, output.write)
                elif op in available:
                    offset, size = available.pop(op)
                    old.seek(offset)
                    transfer(old, size, output.write)
                else:
                    raise ValueError('旧包成员编号无效或重复')
    digest = sha256(output)
    if digest != doc.get('new'):
        raise ValueError('还原结果的 SHA-256 不匹配')
    records(output)
    return digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['make', 'apply'])
    parser.add_argument('old', type=Path)
    parser.add_argument('input', type=Path, help='new ZIP for make, patch for apply')
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    try:
        if os.path.lexists(args.output):
            raise FileExistsError(f'目标已存在，未覆盖 {args.output}')
        # Link only the verified, complete file. link() cannot replace a target
        # created while the job ran. NamedTemporaryFile also cleans up failures.
        with args.old.open('rb') as old, args.input.open('rb') as source, \
                tempfile.NamedTemporaryFile(dir=args.output.parent) as result:
            action = make if args.action == 'make' else apply
            digest = action(old, source, result)
            size = result.seek(0, os.SEEK_END)
            os.link(result.name, args.output)
        print(digest, args.output.name)
        print(size, 'bytes')
    except (OSError, ValueError, BadZipFile, EOFError, zlib.error, RuntimeError) as exc:
        parser.exit(1, f'delta: {exc}\n')


if __name__ == '__main__':
    main()
