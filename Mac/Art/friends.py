"""Render each window friend and its interruptible gestures at desktop size."""
import importlib
import sys

import numpy as np
from PIL import Image

from archive import Bank, dump, res


# A different rig lives in each module. Only the performance clock, baseline
# and the transitions that the player can request are shared.
friends = {'bunny': '垂耳兔', 'seal': '小海豹', 'puff': '卷角云羊', 'pip': '邮差蓝鹊'}
# The courier's stable ID must not shadow Python's package installer.
art = {'pip': 'magpie'}
frames = dict(idle=180, look=72, tap=60, trick=216, carry=72, land=36, doze=48, sleep=180, wake=48)
root = res / 'Friends'


def render(key):
    animal = importlib.import_module(art.get(key, key))
    assert animal.ID == key
    bank = Bank(root/key)

    def sample(image, shadow):
        assert image.mode == 'RGBA' and image.size == (160, 204)
        rect = image.getchannel('A').getbbox()
        x, y, r, b = rect
        if x < 1 or y < 1 or r >= 160 or b >= 204:
            raise ValueError(f'{key} clipped pose {rect}')
        # Same RGB bin centres and untouched alpha as the worker artwork.
        rgba = np.array(image.crop(rect))
        rgba[rgba[:, :, 3] == 0, :3] = 0
        rgba[:, :, :3] = (rgba[:, :, :3] & 248) + 4
        cropped = Image.fromarray(rgba)
        cropped.info.update(image.info)
        tile = bank.add(cropped, hit=True)
        cx, radius, alpha = shadow
        assert 0 <= alpha <= 1 and 0 < radius <= min(cx, 160-cx)
        return [tile, x, y, round(cx), round(radius), round(255*alpha)]

    def shade(action, n):
        if action == 'carry':
            return (80, 45, 0)
        if hasattr(animal, 'shadow'):
            return animal.shadow(action, n)
        x, r, a = animal.SHADOW
        return x, r, a * min(n/9, 1) if action == 'land' else a

    clips = {action: [sample(animal.pose(action, n), shade(action, n)) for n in range(count)]
             for action, count in frames.items()}
    # Neighbouring source frames have almost identical body poses at the
    # same point in a lift. Store those together without dropping a frame.
    # The two endpoints already exist in the normal tracks.
    lifts = {}
    for action, count in frames.items():
        if action == 'carry':
            continue
        paths = [[] for _ in range(count)]
        for k in range(1, 11):
            for n, path in enumerate(paths):
                cx, r, alpha = shade(action, n)
                path.append(sample(animal.lift(action, n, k), (cx, r, alpha*max(0, 1-k/8))))
        lifts[action] = paths
        print(key, action, count, 'lift transitions', flush=True)
    bank.close()
    dump(root/key/'tracks.json', dict(name=animal.NAME, species=friends[key], trick=animal.TRICK,
                                      clips=clips, lifts=lifts))


if __name__ == '__main__':
    root.mkdir(parents=True, exist_ok=True)
    if len(sys.argv) == 1:
        dump(root/'list.json', list(friends))
        importlib.import_module('keepsakes').render(root)
    else:
        for key in sys.argv[1:]:
            render(key)
