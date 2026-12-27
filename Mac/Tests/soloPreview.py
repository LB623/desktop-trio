"""Make the solo edition preview from actual offscreen Retina frames."""
import csv
import json
import math
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from windowsill import FONT, MONO, daylight
from friendPreview import glint

root, out = map(Path, sys.argv[1:])
role, = json.loads((root/'Friends/list.json').read_bytes())
profile = json.loads((root/'Friends'/role/'tracks.json').read_bytes())
name, trick = profile['name'], profile['trick']
rows = list(csv.DictReader((out/'render.csv').open()))
sections = [(0, 0, '轻点，打个招呼'), (100, 0, '双击，'+trick),
            (370, 1, '道具还在空中，也能拎起来'), (600, 1, '放下，再拎一次'),
            (730, 2, '打个盹'), (840, 2, '暂停一下'), (930, 2, '继续做梦'),
            (1010, 2, '轻点，叫醒'+name)]


def board(phase, title):
    im = Image.new('RGB', (1280, 720), '#1c2037')
    im.paste(daylight(phase, True))
    pen = ImageDraw.Draw(im)
    pen.rectangle((0, 512, 1279, 515), '#444966')
    pen.text((58, 564), '底下那仨   /   '+name+' · 单角色体验版',
             font=ImageFont.truetype(FONT, 24), fill='#ffcc7e', anchor='lm')
    pen.text((55, 636), title, font=ImageFont.truetype(FONT, 46), fill='#fff4dc', anchor='lm')
    return im


background = {start: board(phase, title) for start, phase, title in sections}
with subprocess.Popen(['ffmpeg', '-v', 'error', '-xerror', '-i', out/'raw.mkv',
                       '-pix_fmt', 'bgra', '-f', 'rawvideo', '-'], stdout=subprocess.PIPE) as reader, \
     subprocess.Popen(['ffmpeg', '-v', 'error', '-xerror', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                       '-s', '1280x720', '-r', '60', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast',
                       '-threads', '3', '-crf', '14', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                       out/'preview.mp4'], stdin=subprocess.PIPE) as writer:
    font = ImageFont.truetype(MONO, 23)
    for n in range(1140):
        start, phase, title = next(s for s in reversed(sections) if s[0] <= n)
        frame = background[start].copy()
        glint(frame, phase, n)
        pen = ImageDraw.Draw(frame)
        pen.text((1222, 636), f'{n//60:02} / 19 s', font=font, fill='#c8cfe5', anchor='rm')
        pen.rectangle((0, 715, (n+1)*1280//1140, 719), '#ffcc7e')
        # The panel follows a short, eased arc. All motion inside the
        # panel (including recovery from the second press) is from the scene.
        lift = 0
        for a, b, height in [(455, 600, 76), (617, 632, 26)]:
            if a <= n <= b:
                lift = round(height*math.sin(math.pi*(n-a)/(b-a))**2)
        fg = np.frombuffer(reader.stdout.read(160*204*4), 'u1').reshape(204, 160, 4)
        assert not fg[[0, -1]].any() and not fg[:, [0, -1]].any()
        assert fg[:, :, 3].any() and not fg[fg[:, :, 3] == 0].any()
        if lift:
            assert rows[n]['move'] in ('lift', 'carry')
        fg = fg.repeat(2, axis=0).repeat(2, axis=1)
        x, y = 480-lift, 80-lift
        crop = max(0, -y)
        assert not fg[:crop].any()
        fg = fg[crop:]
        bg = np.asarray(frame.crop((x, y+crop, x+320, y+408)), dtype=np.uint16)
        rgb = (bg*(255-fg[:, :, 3:])+127)//255+fg[:, :, 2::-1]
        frame.paste(Image.fromarray(np.minimum(rgb, 255).astype('u1')), (x, y+crop))
        writer.stdin.write(frame.tobytes())
    assert reader.stdout.read() == b'' and reader.wait() == 0
    writer.stdin.close()
    assert writer.wait() == 0
