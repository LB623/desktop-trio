"""Compose the three workers from the drawing rigs and export a macOS app icon."""

import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import skia as sk
from PIL import Image, ImageFilter

import identities
import ink as p
import turn


def plate(x=12, y=12, s=104):
    q = sk.Path()
    q.moveTo(x + 32, y)
    q.lineTo(x + s - 32, y)
    q.cubicTo(x + s - 10, y, x + s, y + 10, x + s, y + 32)
    q.lineTo(x + s, y + s - 32)
    q.cubicTo(x + s, y + s - 10, x + s - 10, y + s, x + s - 32, y + s)
    q.lineTo(x + 32, y + s)
    q.cubicTo(x + 10, y + s, x, y + s - 10, x, y + s - 32)
    q.lineTo(x, y + 32)
    q.cubicTo(x, y + 10, x + 10, y, x + 32, y)
    q.close()
    return q


def backdrop():
    colors = ('fffcd9', 'ffe4a1', 'ff9b42')
    obj = plate()
    for y, rad, col in ((2, 3, '42100c25'), (1, 1.2, '50100c25')):
        brush = p.paint(col)
        brush.setMaskFilter(sk.MaskFilter.MakeBlur(sk.BlurStyle.kNormal_BlurStyle, rad))
        p.move(0, y)
        p.ctx.drawPath(obj, brush)
        p.end()
    paint = p.paint('ffffff')
    paint.setShader(sk.GradientShader.MakeLinear([(45, 12), (76, 116)], [p.rgba(i) for i in colors]))
    p.ctx.drawPath(obj, paint)
    p.ctx.save()
    p.ctx.clipPath(obj, doAntiAlias=True)
    p.ctx.drawPath(plate(12.5, 12.5, 103), p.paint('77ffffff', 1.1))


def head(who, x, y, r, yaw, tilt, eye):
    identities.install(who)
    p.move(x, y, 0, r, r)
    front = who == 'dali'
    turn._head(
        p, 0, 0, yaw, tilt, -2.25 if front else -1, eye, 0.18 if front else 0.55, 0, 0.27 if front else 0.4
    )
    p.end()
    identities.install('dali')


def torso(x, y, r):
    p.move(x, y, 0, r, r)
    for d in (-1, 1):
        p.move(0, 0, 0, d, 1)
        p.poly('d69452', 8, -25, (24, -27, 32, -15, 33, -1), (34, 14), (11, 14), sw=2.3)
        p.poly('ffedc3', 9, -25, (24, -27, 30, -16, 31, -8), (16, -3))
        p.line('fffbdc', 2, 17, -23, (25, -21, 27, -17, 29, -13))
        p.line(p.INK, 1.5, 24, -5, (31, -8))
        p.end()
    turn._body(p, 0, 0, 0, 0.46)
    p.end()


def trio():
    # Rear shoulders stay tucked behind Dali's vest. Only the collars and tools peek out.
    for who, x, d in (('aliu', 26, 1), ('laojiao', 102, -1)):
        p.move(x, 88, 13 * d, d, 1)
        blue = who == 'aliu'
        p.path(
            '405778' if blue else 'dc4d1d', [-27, 29, (-26, -14, -23, -33, -7, -37), (20, -37), (28, 24)], 2.2
        )
        p.poly('567ca7' if blue else 'ff7d24', -21, -15, (-18, -32, -11, -33, 3, -36), (-5, 6), (-21, 11))
        p.line('82a7c9' if blue else 'ffb635', 2.4, -18, -21, (-16, -27, -13, -31, -8, -31))
        p.poly('2c3e67' if blue else 'ffe5b9', -4, -30, (5, -25), (13, -32), (11, -6), (-3, -9), sw=1.8)
        p.poly('91b4cd' if blue else 'fff5d4', -8, -31, (6, -26), (0, -17), (-5, -20), sw=2)
        p.poly('4d6895' if blue else 'ff8625', -15, -29, (-8, -31), (0, -14), (1, 9), (-16, 12), sw=2)
        if blue:
            p.box('d64a35', -12, -19, 3, 6, 1, 1)
            p.box('3b5886', -15, -14, 13, 11, 1.2, 1.5)
            p.line('92bbdb', 1.35, -13, -12, (-5, -12))
        else:
            p.line('ffefce', 5, -13, -8, (-1, -12))
        p.box('2c2f56', -25, 4, 40, 24, 1, 2)
        p.end()
    head('aliu', 37.6, 39.5, 0.79, 0.32, -12, 3.4)
    head('laojiao', 90.4, 39.5, 0.79, -0.32, 10, -3.3)
    torso(62, 130.5, 1.53)
    head('dali', 62, 81.5, 1.06, 0.39, -4, 2.95)


def draw(n, art):
    surf = sk.Surface(n, n)
    p.ctx = surf.getCanvas()
    p.ctx.clear(sk.ColorTRANSPARENT)
    p.ctx.scale(n / 128, n / 128)
    art()
    data = surf.makeImageSnapshot().toarray(
        colorType=sk.ColorType.kRGBA_8888_ColorType, alphaType=sk.AlphaType.kUnpremul_AlphaType
    )
    return Image.fromarray(data)


def master():
    grid, n = 256, 1024
    # Quantize only the illustration. Keep a smooth macOS tile and shadow.
    art = draw(grid * 4, trio)
    rough = art.resize((grid, grid), Image.Resampling.BOX)
    pixel = art.resize((grid, grid), Image.Resampling.NEAREST)
    body = Image.blend(rough, pixel, 0.37).resize((n, n), Image.Resampling.NEAREST)

    def badge():
        backdrop()
        p.ctx.drawImageRect(
            sk.Image.fromarray(
                np.asarray(body),
                colorType=sk.ColorType.kRGBA_8888_ColorType,
                alphaType=sk.AlphaType.kUnpremul_AlphaType,
            ),
            sk.Rect.MakeWH(128, 128),
        )
        p.ctx.restore()

    return draw(n, badge)


def thumbnail(full, n):
    # The 256 and 512 canvases align exactly to the illustration's pixel grid.
    sampling = Image.Resampling.BOX if n >= 256 else Image.Resampling.LANCZOS
    ic = full.resize((n, n), sampling)
    if n > 32:
        return ic
    # Keep the shadow untouched. At tiny sizes, hint eyes, moustache, and brims by hand.
    alpha = ic.getchannel('A')
    ic = ic.filter(ImageFilter.UnsharpMask(0.68, 74, 5))
    ic.putalpha(alpha)
    overlay = ic.copy()
    colors = {
        'k': p.INK,
        'w': 'fff9dc',
        's': 'ffbc77',
        'o': 'ec7a36',
        'y': 'ffc62a',
        'h': 'fff5a3',
        'b': '438fdd',
        'r': 'ff4837',
        'd': '28478d',
        't': 'e46229',
        'v': '77403d',
    }

    def stroke(x, y, text):
        for i, c in enumerate(text):
            if c != '.':
                overlay.putpixel((x + i, y), tuple(bytes.fromhex(colors[c])) + (255,))

    if n == 32:
        stroke(7, 10, 'wwk')
        stroke(11, 9, 'wk')
        stroke(9, 12, 'vwwk')
        stroke(10, 13, 'vv')
        stroke(19, 9, 'kw')
        stroke(23, 10, 'kw')
        stroke(18, 12, 'kkk.kkk')
        stroke(19, 11, 'kkokkk')
        stroke(13, 17, 'hhyyyyyy')
        stroke(11, 18, 'hy')
        stroke(12, 20, 'wwk..wwk')
        stroke(13, 21, 'w....w')
        stroke(16, 23, 'kkkv')
        stroke(15, 24, 'v')
    else:
        stroke(3, 3, 'bbbd..trrr')
        stroke(3, 4, 'dkk..kkkkt')
        stroke(3, 5, 'swks..kwks')
        stroke(3, 6, 'sss.yykks')
        stroke(4, 7, 'd.yhyyy')
        stroke(5, 8, 'hy.hyyy')
        stroke(4, 9, 'y.kk.kkk')
        stroke(6, 10, 'wk.wk')
        stroke(6, 11, 'ssoss')
        stroke(6, 12, 'ssvv')
    return Image.blend(ic, overlay, 0.65)


def build(output):
    output.parent.mkdir(parents=True, exist_ok=True)
    full = master()
    with tempfile.TemporaryDirectory(suffix='.iconset') as directory:
        for points in (16, 32, 128, 256, 512):
            for scale, suffix in ((1, ''), (2, '@2x')):
                pixels = points * scale
                image = full if pixels == full.width else thumbnail(full, pixels)
                image.save(Path(directory) / f'icon_{points}x{points}{suffix}.png', compress_level=9)
        subprocess.run(['/usr/bin/iconutil', '-c', 'icns', '-o', str(output), directory], check=True)


if __name__ == '__main__':
    if len(sys.argv) != 2 or Path(sys.argv[1]).suffix.lower() != '.icns':
        raise SystemExit('用法  python Art/icon.py <输出路径.icns>')
    build(Path(sys.argv[1]))
