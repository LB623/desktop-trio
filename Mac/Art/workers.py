"""Render the independent workers and rebuild their boot, palm and pupil data."""
import json
import sys
from math import cos, radians, sin

import numpy as np
from PIL import Image
from scipy.ndimage import binary_dilation, label

import actions, character, helmet, hop, identities, ink, pickup, tap, thumb, turn
from archive import Bank, dump, res


def silhouette(tile, feet=None):
    # Exclude cast shadows and loose hearts. The two walking shadows may
    # overlap below row 186, so test the actual boot drawing in this band.
    a = np.asarray(tile.getchannel('A'))
    square = np.ones((3,3), bool)
    parts, _ = label(a >= 128, square)
    sizes = np.bincount(parts.ravel())[1:]
    assert sizes.max() > 10000
    body = parts == 1 + np.argmax(sizes)
    if feet is not None:
        body[186:] &= feet
    rim = binary_dilation(body, square) & (a >= 16)
    rim[186:] = False
    return np.packbits(body | rim, bitorder='little').tobytes()


def wrists_and_feet(bones):
    return [[round(a*2,3) for a in bones[j][0][:2]]
            for j in ('nearBoot','farBoot','nearHand','farHand')]


def pack(skin):
    who, costume = identities.install_art(skin)
    folder = res/'Characters'/who/'Skins'/costume
    bank = Bank(folder)
    spec = dict(fps=60, cols=8, rows=8, w=256, h=204, x=[], clips={}, eyes=[])
    order, anchors, masks = [], [], bytearray()
    home = json.loads((actions.base/'bake.json').read_text())[0]

    def add(name, tile, points, offset=-24, mask=None):
        edge = tile.getbbox()
        assert tile.size == (256,204) and edge[0]+offset > 0 and edge[1] > 0
        assert edge[2] < 256 and edge[3] < 204, (skin, name, edge)
        spec['clips'].setdefault(name,[len(order),0])[1] += 1
        order.append(bank.add(tile))
        spec['x'].append(offset)
        anchors.append(points)
        masks.extend(silhouette(tile) if mask is None else mask)

    for name, clip in actions.actions().items():
        for i, (s,b) in enumerate(clip):
            tile, offset = actions.frame(name,i,clip)
            mask = None
            if name in ('home','blink'):
                x,y = b['head'][0][:2]
                a = radians(s['pitch'])
                eyes = []
                for u,v in ((.25,1.36),(18.55,.04)):
                    eyes.extend([round(2*(x+cos(a)*u-sin(a)*v),3),round(2*(y+sin(a)*u+cos(a)*v),3)])
                height = round(1-.94*s['blink'],3)
                spec['eyes'].append(eyes+[round(height*identities.LID,4) if who=='aliu' else height])
            if name in ('approach','back'):
                bones = {k:(tuple(u[:2]),tuple(v[:2])) for k,(u,v) in b.items()}
                legs = ink.render(128,offset/2,lambda: [ink.leg(bones,s,k) for k in ('far','near')])
                mask = silhouette(tile,np.asarray(legs.getchannel('A'))[186:]>0)
            add(name,tile,wrists_and_feet(b),offset,mask)

    def clip(fn, n):
        return [fn(home,i) for i in range(n)]
    gestures = dict(warm=clip(character.ready,94), toe=clip(character.impatient,107),
                    nap=clip(character.sleepy,61), wake=clip(character.startle,44),
                    nuzzle=clip(character.nuzzle,63), helmet=helmet.poses(home),
                    thumb=thumb.poses(home), **pickup.clips(home))
    painters = dict(warm=character.draw_ready, nap=character.draw_nap, helmet=helmet.draw,
                    thumb=thumb.draw, pickup=pickup.draw, swing=pickup.draw, land=pickup.draw)
    for name, poses in gestures.items():
        for s,b in poses:
            bones = {k:(tuple(u[:2]),tuple(v[:2])) for k,(u,v) in b.items()}
            def draw():
                if name in painters:
                    painters[name](ink,bones,s)
                else:
                    ink.draw_worker(bones,s)
            add(name,ink.render(128,-12,draw),wrists_and_feet(b))
    for name, poses in dict(turn=turn.frames(home,ink), hopForward=hop.frames(home,ink,True),
                            hopBack=hop.frames(home,ink,False), **tap.clips(home,ink)).items():
        for tile, points in poses:
            add(name,tile,points)

    # The same yawn and lookout play both in and out of the table scene.
    if who in ('aliu','laojiao'):
        import carry
        name,mid = ('yawn',153) if who=='aliu' else ('watch',245)
        for i in range(carry.LENGTH[name]):
            tile = Image.new('RGBA',(256,204))
            solid = Image.new('RGBA',tile.size)
            layers = []
            for key,(sprite,left,top,z) in sorted(carry.layers(who,name,i).items(),key=lambda it:it[1][-1]):
                original = sprite
                if who=='laojiao':
                    sprite = sprite.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
                    left = mid-(left-mid)-sprite.width/2
                pos = (round(2*(left-mid+52)),round(2*top))
                layers.append((original,pos,who=='laojiao'))
                tile.alpha_composite(sprite,pos)
                if key.startswith(who):
                    solid.alpha_composite(sprite,pos)
            ink.compose_picture(tile,layers,clear=True)
            mask = np.packbits(np.asarray(solid.getchannel('A'))>=16,bitorder='little').tobytes()
            add(name,tile,wrists_and_feet(carry._gesture(i,name=='watch')[1]),mask=mask)
    bank.close()
    for key, data in [('order',order),('scene',spec),('anchors',anchors)]:
        dump(folder/(key+'.json'),data)
    (folder/'hit.bin').write_bytes(masks)


if __name__ == '__main__':
    pack(sys.argv[1])
