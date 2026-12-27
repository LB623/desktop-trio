"""The lamp, sensor state and LCD come from the same simulated board tick."""
import csv
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

from friendPreview import amber, paper, board, glint, place, face

out = Path(sys.argv[1])
with (out/'palm-film.tsv').open() as stream:
    rows = list(csv.DictReader(stream, delimiter='\t'))
ram = np.fromfile(out/'palm-film.bin', dtype='u1').reshape(-1, 4, 128)
bits = np.unpackbits(ram[:, :, None, :], axis=2, bitorder='little').reshape(-1, 32, 128)
colours = np.array([[197, 218, 155], [24, 41, 49]], dtype='u1')
total = len(rows)
assert len(ram) == total == 1080
movie = out/'掌心萤火.mp4'
descriptions = {
    'idle': ('掌心萤火', '按下模拟按键，叫小满放飞萤火虫。'),
    'hand': ('掌心亮起来了', '看她捧着光，慢慢抬起手。'),
    'up': ('飞出屏幕', '从掌心飞向窗外，灯还没亮。'),
    'lamp': ('躲进了小灯', '试着遮住模拟光敏元件。'),
    'search': ('跑到哪儿去了？', '小满四下寻找。松开手试试。'),
    'back': ('它飞回来了', '小灯熄灭，萤火虫落回帽檐。'),
    'brim': ('停一小会儿', '小满接住了刚才放走的光。'),
}
signals = dict(waiting='等待连接', connected='同步中', lost='通信中断', off='失联清屏')


def bulb(im, rgb, shade):
    # Pixel indicator uses the simulated duty values directly at its core.
    d = ImageDraw.Draw(im)
    cx, cy = 562, 609
    bg = (28, 32, 55)
    for radius in range(66, 20, -3):
        m = (1-radius/67)**3
        tint = tuple(min(255, round(b+c*m)) for b, c in zip(bg, rgb))
        d.ellipse((cx-radius, cy-radius, cx+radius, cy+radius), fill=tint)
    for r, width in enumerate([3, 5, 7, 8, 8, 8, 8, 7, 6, 5, 4]):
        x, y = cx-width*3, cy-31+r*5
        d.rectangle((x-3, y, cx+width*3+2, y+4), '#aeb6d0')
        if r:
            d.rectangle((x, y, cx+width*3-1, y+4), rgb)
    for y in (26, 34):
        d.rectangle((cx-13, cy+y, cx+12, cy+y+4), '#7b819d')
    d.text((cx, 672), '已遮光' if shade else 'RGB 模拟灯', font=face(18), fill=amber if shade else '#c6cce1', anchor='mm')


with subprocess.Popen(['ffmpeg', '-v', 'error', '-xerror', '-i', out/'mac.mkv', '-pix_fmt', 'bgra',
                       '-f', 'rawvideo', '-'], stdout=subprocess.PIPE) as source, \
     subprocess.Popen(['ffmpeg', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '1280x720',
                       '-r', '60', '-i', '-', '-c:v', 'libx264', '-threads', '3', '-preset', 'veryfast',
                       '-crf', '14', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', movie], stdin=subprocess.PIPE) as sink:
    was_lost = False
    for i, row in enumerate(rows):
        assert int(row['frame']) == i and bits[i].sum() == int(row['ink'])
        rgb = tuple(int(row[channel]) for channel in ('red', 'green', 'blue'))
        phase, link = row['phase'], row['link']
        title, words = descriptions[phase]
        signal = signals[link]
        if link == 'lost':
            was_lost = True
            title, words = '试着断开连接', '暂时停发，等小屏清空。'
        elif link == 'off':
            assert not any(rgb) and not bits[i].any()
            title, words = '掉线后安静下来', '灯已熄灭，小屏等待重新连接。'
        elif was_lost and link == "waiting":
            title, words = "重新握手", "等待新画面，旧灯保持熄灭。"
        elif was_lost and link == "connected":
            title, words = '接着刚才的动作', '重新连接，跟上此刻的阵容。'
            signal = '已重连'
        elif phase == "lamp" and i > 600:
            title, words = "又亮起来了", "这次，让模拟小屏断开连接。"
        elif phase == "idle" and i > 300:
            title, words = '回到窗边', '伙伴们继续各自活动。'
        im = board('company', 2, '', '', signal).copy()
        glint(im, 2, i)
        raw = source.stdout.read(1280*552*4)
        assert len(raw) == 1280*552*4
        place(im, raw, 1)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 516, 680, 719), '#1c2037')
        d.rectangle((49, 546, 58, 555), amber)
        d.text((72, 550), '掌心萤火   /   模拟联调', font=face(20), fill=amber, anchor='lm')
        d.text((46, 609), title, font=face(40), fill=paper, anchor='lm')
        assert d.textlength(words, font=face(22)) < 449
        d.text((48, 667), words, font=face(22), fill='#d5daeb', anchor='lm')
        bulb(im, rgb, int(row['covered']))
        im.paste(Image.fromarray(colours[bits[i]]).resize((512, 128), Image.Resampling.NEAREST), (704, 562))
        d.rectangle((0, 512, (i+1)*1280//total, 515), amber)
        sink.stdin.write(im.tobytes())
    assert not source.stdout.read(1)
assert source.returncode == sink.returncode == 0
panel = subprocess.check_output(['ffmpeg', '-v', 'error', '-xerror', '-i', movie, '-vf',
                                 'crop=512:128:704:562:exact=1,scale=128:32:flags=neighbor',
                                 '-pix_fmt', 'gray', '-f', 'rawvideo', '-'])
assert np.array_equal(np.frombuffer(panel, dtype='u1').reshape(-1, 32, 128) < 112, bits)
print('PASS 1080 Mac frames, 4,423,680 decoded LCD pixels')
