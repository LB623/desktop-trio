"""Read premultiplied Retina frames and the simulated controller's real LCD bytes."""
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

from friendPreview import board, glint, place, read_rows

out = Path(sys.argv[1])
mac = read_rows(out/'gifts.csv')
display = read_rows(out/'display.csv')
ram = np.fromfile(out/'display.bin', dtype='u1').reshape(-1, 4, 128)
bits = np.unpackbits(ram[:, :, None, :], axis=2, bitorder='little').reshape(-1, 32, 128)
colours = np.array([[197, 218, 155], [24, 41, 49]], dtype='u1')
total = 1080
assert len(mac) == len(display) == len(bits) == total
for i, (a, b) in enumerate(zip(mac, display)):
    assert int(a['frame']) == int(b['frame']) == i
    assert bits[i].sum() == int(b['ink'])
    if i > 1:
        assert int(b['count']) == 2 and int(b['ink'])
assert [int(mac[i]['receipts']) for i in (359, 719, 1079)] == [1, 1, 2]
assert [sum(a['prop'] == 'star' for a in mac[i:i+360]) for i in (0, 360, 720)] == [75, 30, 75]
movie = out/'隔天回礼.mp4'
chapters = [('泡泡送来一颗星', '第一天，奶糖接稳了，才会记得这份礼物。'),
            ('草莓飞到一半', '模拟次日重逢。拎走泡泡，回礼留到下次。'),
            ('这次，接住了', '再次见面，奶糖把草莓送到泡泡头顶。')]
with subprocess.Popen(['ffmpeg', '-v', 'error', '-xerror', '-i', out/'mac.mkv', '-pix_fmt', 'bgra',
                       '-f', 'rawvideo', '-'], stdout=subprocess.PIPE) as source, \
     subprocess.Popen(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1280x720',
                       '-r', '60', '-i', '-', '-c:v', 'libx264', '-threads', '3', '-preset', 'veryfast',
                       '-crf', '14', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', movie], stdin=subprocess.PIPE) as sink:
    for i, row in enumerate(mac):
        take = int(row['take'])
        name = ('hello', 'berry', 'bubble')[take]
        title, words = chapters[take]
        signal = '同步中' if int(display[i]['ink']) else '等待连接'
        im = board(name, take, title, words, signal, series='隔天回礼', count=3).copy()
        glint(im, take, i)
        raw = source.stdout.read(1280*552*4)
        assert len(raw) == 1280*552*4
        place(im, raw, 1)
        im.paste(Image.fromarray(colours[bits[i]]).resize((512, 128), Image.Resampling.NEAREST), (704, 562))
        ImageDraw.Draw(im).rectangle((0, 512, (i+1)*1280//total, 515), '#ffcc7e')
        sink.stdin.write(im.tobytes())
    assert not source.stdout.read(1)
assert source.returncode == sink.returncode == 0
panel = subprocess.check_output(['ffmpeg', '-v', 'error', '-xerror', '-i', movie, '-vf',
                                 'crop=512:128:704:562:exact=1,scale=128:32:flags=neighbor',
                                 '-pix_fmt', 'gray', '-f', 'rawvideo', '-'])
assert np.array_equal(np.frombuffer(panel, dtype='u1').reshape(-1, 32, 128) < 112, bits)
print('PASS 1080 Mac frames, two days, 4,423,680 decoded LCD pixels')
