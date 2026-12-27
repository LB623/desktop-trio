"""Join a real Studio capture to Metal readbacks and the firmware's LCD bytes."""
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

from alpha import premultiplied
from friendPreview import board, glint, place

intro_frames = 960
scene_frames = 1200
raw_size = 1280 * 552 * 4
colours = np.array([[197, 218, 155], [24, 41, 49]], dtype='u1')
chapters = [
    ('hello', 0, '小芽来摘星', '在工坊里画好的小芽，带着自己的拿手戏来了。'),
    ('berry', 2, '松手，歇一会儿', '拎起来，再轻轻放下。看两边怎么睡着、醒来。'),
    ('bubble', 0, '让豆丁来试试', '试用另一份作品。取消试用，小芽就回来了。'),
    ('carry', 1, '窗边多了一位伙伴', '小芽、绵绵和啾啾各有各的节奏。'),
]


def inspect_movie(path, frames, height=720):
    probe = subprocess.check_output([
        'ffprobe', '-v', 'error', '-threads', '2', '-select_streams', 'v:0',
        '-count_frames', '-show_entries',
        'stream=codec_name,width,height,pix_fmt,avg_frame_rate,nb_read_frames,duration',
        '-of', 'json', path,
    ])
    stream = json.loads(probe)['streams'][0]
    assert stream['codec_name'] == 'h264' and stream['pix_fmt'] == 'yuv420p', stream
    assert (stream['width'], stream['height'], stream['avg_frame_rate']) == (1280, height, '60/1'), stream
    assert int(stream['nb_read_frames']) == frames and abs(float(stream['duration'])-frames/60) < .001, stream


def shot_scale(source):
    # Choose one camera per take, never chase the figure frame by frame.
    # At 2×, the foot line at source y=510 stays on the same window sill.
    zoom = [2, 2, 2, 1]
    assert source.stat().st_size == scene_frames * raw_size
    with source.open('rb') as stream:
        for i in range(scene_frames):
            raw = stream.read(raw_size)
            layer = Image.frombuffer('RGBA', (1280, 552), raw, 'raw', 'RGBA', 0, 1)
            bounds = layer.getbbox()
            assert bounds is not None, ('empty scene', i)
            x, y, right, bottom = bounds
            assert 0 < x < right < 1280 and 50 < y < bottom < 552, ('clipped scene', i, bounds)
            if x <= 320 or right >= 960 or y <= 280 or bottom >= 536:
                zoom[i//300] = 1
    return zoom


def compose(out, intro):
    inspect_movie(intro, intro_frames)
    source = out/'scene.bgra'
    zoom = shot_scale(source)
    ram = np.fromfile(out/'lcd.bin', dtype='u1').reshape(-1, 4, 128)
    bits = np.unpackbits(ram[:, :, None, :], axis=2, bitorder='little').reshape(-1, 32, 128)
    assert len(bits) == scene_frames and bits.any(axis=(1, 2)).all(), 'missing LCD pose'
    movie = out/'我的伙伴.mp4'
    scene = out/'scene.mp4'
    with source.open('rb') as stream, subprocess.Popen([
        'ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
        '-video_size', '1280x720', '-framerate', '60', '-i', '-', '-an', '-filter_threads', '1',
        '-c:v', 'libx264', '-threads', '2', '-preset', 'veryfast', '-crf', '13', '-pix_fmt', 'yuv420p',
        '-movflags', '+faststart', scene,
    ], stdin=subprocess.PIPE) as sink:
        for i in range(scene_frames):
            take = i//300
            name, phase, title, words = chapters[take]
            im = board(name, phase, title, words, '同步中', series='我的伙伴', count=4).copy()
            glint(im, phase, i)
            place(im, stream.read(raw_size), zoom[take])
            panel = Image.fromarray(colours[bits[i]]).resize((512, 128), Image.Resampling.NEAREST)
            im.paste(panel, (704, 562))
            ImageDraw.Draw(im).rectangle((0, 512, (i+1)*1280//scene_frames, 515), '#ffcc7e')
            sink.stdin.write(im.tobytes())
    assert sink.returncode == 0
    inspect_movie(scene, scene_frames)

    # Concatenate without another colour conversion or generation of H.264.
    def entry(path):
        value = str(path.resolve()).replace("'", "'\\''")
        return "file 'file:" + value + "'\n"
    subprocess.run([
        'ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-protocol_whitelist', 'file,pipe',
        '-f', 'concat', '-safe', '0', '-i', 'pipe:0', '-map', '0:v:0', '-c', 'copy',
        '-movflags', '+faststart', movie,
    ], input=(entry(intro)+entry(scene)).encode(), check=True)
    inspect_movie(movie, intro_frames + scene_frames)
    decoded = subprocess.check_output([
        'ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-threads', '2', '-i', movie, '-filter_threads', '1',
        '-vf', f'trim=start_frame={intro_frames},crop=512:128:704:562:exact=1,scale=128:32:flags=neighbor',
        '-pix_fmt', 'gray', '-f', 'rawvideo', '-',
    ])
    observed = np.frombuffer(decoded, dtype='u1').reshape(-1, 32, 128) < 112
    assert np.array_equal(observed, bits), 'decoded LCD differs from the firmware'
    print('PASS 960 Studio and 1200 Metal frames, zoom', zoom)
    print('PASS 2160 decoded frames, 36 seconds, 4,915,200 LCD pixels match')
    print(movie)


def proofs(out):
    # Keep both review backgrounds independent from the window-sill movie.
    graph = (
        f'[0:v]{premultiplied}split[a][b];'
        'color=c=0xFAEFD9:s=1280x552:r=60[light];'
        'color=c=0x272D45:s=1280x552:r=60[dark];'
        '[light][a]overlay=shortest=1:alpha=premultiplied:format=rgb[lo];'
        '[dark][b]overlay=shortest=1:alpha=premultiplied:format=rgb[hi];'
        '[lo][hi]vstack,format=yuv420p,split[normal][repeat];'
        '[repeat]setpts=2*N,fps=60:round=up[slow]'
    )
    codec = ['-threads', '2', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '13', '-movflags', '+faststart']
    subprocess.run([
        'ffmpeg', '-nostdin', '-v', 'error', '-xerror', '-f', 'rawvideo', '-pixel_format', 'bgra',
        '-video_size', '1280x552', '-framerate', '60', '-i', out/'scene.bgra',
        '-filter_complex_threads', '2', '-filter_complex', graph,
        '-map', '[normal]', *codec, out/'normal.mp4',
        '-map', '[slow]', *codec, out/'slow.mp4',
    ], check=True)
    inspect_movie(out/'normal.mp4', scene_frames, 1104)
    inspect_movie(out/'slow.mp4', scene_frames*2, 1104)
    print('PASS both backgrounds at 1x and 0.5x')


if __name__ == '__main__':
    target = Path(sys.argv[1])
    compose(target, Path(sys.argv[2]) if len(sys.argv) > 2 else target/'intro.mp4')
    proofs(target)
