"""Exercise the release reader with independent JSON and IDX1 fixtures."""
import json
from pathlib import Path
import statistics
import struct
import subprocess
import sys
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'Art'))
from indexpack import encode, encode_index


def fixtures(base):
    def manifest(count=1, version=8):
        return json.dumps(dict(version=version, pages=[[0,1,2**21]]*count, palette=[])).encode()

    def sample(name, header, blob, fallback=False):
        d=base/name
        d.mkdir(parents=True)
        (d/'pages.json').write_bytes(header)
        (d/'poses.bin').write_bytes(b'0')
        if blob is not None:
            (d/'index.bin').write_bytes(blob)
        if fallback:
            (d/'index.json').write_bytes(b'[[0,0,1,1]]')
        return d

    def packet(header, rows):
        buf=b''.join(((p<<40)|(a<<19)|(w<<9)|h).to_bytes(6,'little') for p,a,w,h in rows)
        data=b''.join(buf[i::6] for i in range(6))
        return struct.pack('<4sIII',b'IDX1',len(rows),zlib.crc32(header),zlib.crc32(data))+data

    meta=manifest()
    good=encode([[0,0,1,1]],meta)
    sample('good-json',meta,None,True)
    sample('bad-missing',meta,None)
    sample('bad-stale',meta,good[:-1],True)
    sample('bad-extra',meta,good+b'\0')
    sample('bad-empty',meta,packet(meta,[]))
    sample('bad-other-sheet',manifest(2),good)
    for i in (0,4,8,12,16,21):
        blob=bytearray(good)
        blob[i]^=1
        sample('bad-bit-'+str(i),meta,blob)
    for n in (255,256,257):
        header=manifest(n)
        d=sample('good-pages-'+str(n),header,None)
        encode_index(d,[[n-1,2**21-16,640,420]])
        assert (d/'index.bin').exists()==(n<=256)
    sample('bad-pages',manifest(257),packet(manifest(257),[[0,0,1,1]]))
    sample('good-v7-end',manifest(1,7),packet(manifest(1,7),[[0,2**21-20,640,420]]))
    sample('bad-v7-end',manifest(1,7),packet(manifest(1,7),[[0,2**21-19,640,420]]))
    for name,rows in {
        'page':[(1,0,1,1)], 'short':[(0,2**21-15,1,1)], 'end':[(0,2**21-1,1,1)],
        'zero':[(0,0,0,1)],'width':[(0,0,641,1)],'height':[(0,0,1,421)],
        'duplicate':[(0,0,1,1),(0,0,1,1)],'order':[(0,42,1,1),(0,0,1,1)],
        'overlap':[(0,0,1,1),(0,15,1,1)]
    }.items():
        sample('bad-'+name,meta,packet(meta,rows))
    for row in [[0,2**21-1,1,1],[0,2**21,1,1],[0,-1,1,1],[False,0,1,1],[0,0,1,0]]:
        try:
            encode([row],meta)
        except ValueError:
            continue
        raise AssertionError(row)


def prepare(source, work):
    indexes=sorted(p for p in source.rglob('index.json') if (p.parent/'pages.json').is_file())
    assert indexes
    (work/'names.txt').write_text('\n'.join(str(f.parent.relative_to(source)) for f in indexes))
    sizes=[0]*4
    for path in indexes:
        folder=work/'packed'/path.parent.relative_to(source)
        folder.mkdir(parents=True,exist_ok=True)
        subprocess.run(['cp','-c',path.parent/'pages.json',path.parent/'poses.bin',folder],check=True)
        data=path.read_bytes()
        encode_index(folder,json.loads(data))
        out=folder/'index.bin'
        packed=out.read_bytes() if out.exists() else (folder/'index.json').read_bytes()
        for i,body in enumerate((data,packed)):
            sizes[i]+=len(body)
            sizes[i+2]+=len(zlib.compress(body,9))
    print('Indexes',len(indexes),'raw then zlib level 9, JSON and IDX1',sizes)
    fixtures(work/'fixtures')
    folder=next(f.parent for f in indexes if 'lane' not in json.loads((f.parent/'pages.json').read_bytes()))
    test=work/'fixtures'/'unaligned'
    test.mkdir()
    subprocess.run(['cp','-c',folder/'pages.json',folder/'poses.bin',test],check=True)
    encode_index(test,[[0,1,1,1]])


def run(source,work):
    helper=work/'index-check'
    names=work/'names.txt'
    target=work/'packed'
    subprocess.run([helper,'--fixtures',work/'fixtures'],check=True)
    subprocess.run([helper,'--match',target,names,source],check=True)
    results={'JSON':[],'IDX1':[]}
    for directory in [source,target,target,source]*3:
        row=subprocess.check_output([helper,'--bench',directory,names],text=True).split()
        key='JSON' if directory==source else 'IDX1'
        results[key].append(list(map(float,row[2:])))
        print(key,*row)
    print('median per fresh process, bank loading ms / physical MiB / resident MiB / heap MiB')
    for key,values in results.items():
        print(key,*(round(statistics.median(v),3) for v in zip(*values)))


if __name__=='__main__':
    action=sys.argv[1]
    source,work=map(Path,sys.argv[2:])
    (prepare if action=='prepare' else run)(source.resolve(),work.resolve())
