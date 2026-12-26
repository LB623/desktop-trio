"""Run after film.sh with its FFV1 work directory as the first argument."""
import json
from pathlib import Path
import struct
import subprocess
import sys
from alpha import premultiplied


OUT = Path(__file__).resolve().parents[1] / 'Review/过程' / '摸鱼离屏'
STILLS = OUT / '透明帧'
SIZE = (864, 348)
RATE = 60

# Half-open source ranges. The toys start at 24, 54, 84 and the last one
# returns to idle at 312. The two dreams leave at 320/420, wake ends at 600.
# Retain six home frames on either side of each performance.
CUTS = [
    ('basic', 18, 318, 'f7efdd', 'f9d8ae', (129, 154, 187, 237)),
    ('boost', 18, 318, 'd3d8f4', 'ffd7bf', (129, 154, 187, 237)),
    ('night', 18, 318, '14213f', '46547b', (129, 154, 187, 237)),
    ('dream', 15, 615, '171733', '494470', (300, 342, 442, 564)),
]


def probe(path):
    info = subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_streams',
        '-of', 'json', str(path)])
    stream = json.loads(info)['streams'][0]
    if ((stream['width'], stream['height']) != SIZE or
            stream['avg_frame_rate'] != f'{RATE}/1'):
        raise ValueError(f'Expected full-size 60 Hz source in {path}')
    return stream


def main(work):
    inputs, filters, stills, selected = [], [], [], []
    offset = 0
    for j, (mode, start, end, top, bottom, keys) in enumerate(CUTS):
        source = work / f'{mode}.mkv'
        info = probe(source)
        if info['codec_name'] != 'ffv1' or info['pix_fmt'] != 'bgra':
            raise ValueError(f'Expected the transparent FFV1 from film.sh in {source}')
        inputs.extend(['-threads', '2', '-i', str(source)])
        # Matroska rounds individual timestamps to milliseconds. Restore
        # frame n to n/60 before the overlay so framesync never repeats a pose.
        filters.extend([
            f'[{j}:v]settb=1/60,setpts=N,split=2[src{j}][art{j}]',
            f'[src{j}]{premultiplied}trim=start_frame={start}:end_frame={end},setpts=N[fg{j}]',
            f'gradients=s=864x348:r=60:c0=0x{top}:c1=0x{bottom}:'
            f'x0=432:y0=0:x1=432:y1=348:n=2:speed=0:seed=7[bg{j}]',
            f'[bg{j}][fg{j}]overlay=shortest=1:repeatlast=0:alpha=premultiplied:format=rgb[o{j}]',
        ])

        # SpriteKit readback is premultiplied. PNG readers expect straight
        # RGB. Keep source frame numbers and the alpha plane untouched.
        expr = '+'.join(f'eq(n,{i})' for i in keys)
        filters.append(f"[art{j}]{premultiplied}select='{expr}',format=gbrap,"
                       f"unpremultiply=inplace=1:planes=7,format=rgba[png{j}]")
        stills.extend(['-map', f'[png{j}]', '-c:v', 'png', '-threads', '1',
                       '-fps_mode', 'vfr', '-enc_time_base', '1:60', '-frame_pts', '1',
                       str(STILLS / f'{mode}_i%03d.png')])
        selected.extend(offset + i - start for i in keys)
        print(f'{mode}  {start}..{end-1} → {offset}..{offset+end-start-1}')
        offset += end - start

    joined = ''.join(f'[o{j}]' for j in range(len(CUTS)))
    expr = '+'.join(f'eq(n,{i})' for i in selected)
    filters.extend([
        f'{joined}concat=n={len(CUTS)}:v=1:a=0,settb=1/60,setpts=N,split=2[cut][grid]',
        '[cut]scale=iw:ih:out_color_matrix=bt709:out_range=tv,format=yuv420p[video]',
        f"[grid]select='{expr}',format=rgb24,tile=2x{len(selected)//2}:padding=4:color=0x171733[index]",
    ])
    STILLS.mkdir(parents=True, exist_ok=True)
    movie = OUT / '摸鱼预览.mp4'
    subprocess.run([
        'ffmpeg', '-nostdin', '-y', '-v', 'error', *inputs,
        '-filter_complex_threads', '3', '-filter_complex', ';'.join(filters),
        '-map', '[video]', '-fps_mode', 'vfr', '-enc_time_base', '1:60',
        '-c:v', 'libx264', '-threads', '3', '-crf', '13', '-preset', 'fast',
        '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
        '-movflags', '+faststart', str(movie),
        '-map', '[index]', '-frames:v', '1', '-c:v', 'png', '-threads', '1',
        '-update', '1', str(OUT / '关键帧索引.png'), *stills,
    ], check=True)

    info = probe(movie)
    if int(info['nb_frames']) != offset or abs(float(info['duration']) - offset/RATE) > 0.0001:
        raise ValueError(f'Cut length differs from the {offset} selected frames')
    for mode, _, _, _, _, keys in CUTS:
        for i in keys:
            image = STILLS / f'{mode}_i{i:03d}.png'
            with image.open('rb') as f:
                header = f.read(26)
            if struct.unpack(">IIBB", header[16:26]) != (*SIZE, 8, 6):
                raise ValueError(f'Expected an 864×348 8-bit RGBA still in {image}')
    print(f'{movie}  {offset} frames at {RATE} fps  {offset/RATE:.2f} s  {len(selected)} transparent stills')


if __name__ == '__main__':
    main(Path(sys.argv[1]))
