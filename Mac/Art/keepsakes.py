"""Window gifts. Sockets use unmirrored 160 × 204 pixels, Y down."""
from math import cos, radians, sin

from PIL import Image, ImageColor

import bunny
import magpie
import puff
import seal
from archive import dump


# Authored at 2×. One clear pixel around every edge, with a one-pixel
# overlap on the receiving silhouette at a centre-to-contact distance of 10.
STAR = """
..........##..........
.........####.........
.........#yy#.........
........##ww##........
........#wwyy#........
.......##wyyg##.......
.......#wyyyyg#.......
.#######yyyyyg#######.
##wwwwyyyyyyyyyyyggg##
#yyyyyyyyyyyyyyyyyggg#
##ggyyyyyyyyyyyyygoo##
.##ggyy##yyyy##ygoo##.
..##ggy##yyyy##ygo##..
...##gy##yyyy##yo##...
....##gyyoyyoyyg##....
....#gyyyyrryyygo#....
...##gyyyyyyyyggo##...
...#gyyygggggggggo#...
...#gygggo##ooggoo#...
..##gggo##..##oogo##..
..#go###......###oo#..
..###............###..
"""

BERRY = """
............#####.....
.......###.##lll#.....
......##l###lcce#.....
....###clc#lcce####...
..##rrr#ccccc##rrr##..
.##hhrrr#eee#rhhhhr##.
.#hwwhrrr###rhmmmmmr#.
##mwwmmmr###mmmmmmmr##
#hmwmmmmrrrrmmmmmmmmr#
#hmmmmmmmmmmmmmyymmmr#
#hmmmmmmmmyymmmwymmmr#
#hmmmyymmmwymmmmmmmrr#
##rmmwymmmmmmmmmmmrr##
.#rrmmmmmmmmmyymmmrr#.
.##rmmmmmmmmmwymmmr##.
..##rrmmmmmmmmmmmrr#..
...##rrmmyymmmmmrr#...
....##rrmwymmmmrr#....
.....##rrrmmmmrr#.....
......###rrrrr##......
........##rr##........
..........##..........
"""

LETTER = """
......................
......................
......................
......................
......................
.####################.
######################
##wwwwwwwwwwwwwwwwww##
#b#wwwwwwwwwwwwwwww#b#
#bb##wwwwwwwwwwww##bb#
#bwbb##wwwwwwww##bbwb#
#bwwwbb########bbwwwb#
#bwwwww#hh##mm#wwwwwb#
#bwwww##hmhhmm##wwwwb#
#bwww#bb#mmmm#bb#wwwb#
#bww#bwww#rr#wwwb#wwb#
#bw#bwwwww##wwwwwb#wb#
#b#bwwwwwwwwwwwwwwb#b#
##bbbbbbbbbbbbbbbbbb##
##bbbbbbbbbbbbbbbbbb##
######################
.####################.
"""

PLANE = """
....................##
..................####
................##ww##
..............##wwwb#.
............##wwwwbb#.
..........##wwwwwbb##.
........##wwwwwbbbw#..
......##wwwwwbbbbw##..
....##wwwwwbbbwwwb#...
..##wwwwbbbbwwwwb##...
##wwwwbbbbwwwwwwb#....
####bbbbwwwwwwwb##....
..#####bwwwwwwbb#.....
.....###bwwwwbb##.....
......##bbbwbbb#......
.......##bbbb##.......
.......#b######.......
........#b####........
........#b###.........
.........###..........
.........###..........
..........#...........
"""

INK = {'.':'00000000', '#':'261833', 'g':'ffaf21', 'o':'ef7126', 'y':'ffdb45', 'b':'83cef5',
       'w':'fff9cb', 'h':'ff9588', 'r':'b02448', 'm':'ff4459',
       'l':'b8f361', 'c':'46cb71', 'e':'237448'}


def sprite(rows):
    assert len(rows.split()) == 22 and all(len(line) == 22 for line in rows.split())
    image = Image.new('RGBA', (24, 24))
    for y, row in enumerate(rows.split(), 1):
        for x, symbol in enumerate(row, 1):
            image.putpixel((x, y), ImageColor.getcolor('#'+INK[symbol], 'RGBA'))
    return image


def ear(rig):
    return bunny._root(rig, 1)[0] + 4.7


def crest(rig):
    w, h = seal._params(rig)
    angle = radians(rig.roll)
    return rig.cx - 4*w*cos(angle) + 27*h*sin(angle)


def wool(rig):
    return puff._socket(rig, -1, -26+rig.bob)[0]


def cap(rig):
    return magpie._socket(rig, 1, -29.42+rig.cap)[0]


def contacts(actor, socket):
    # Follow the same tuft through compression and rebound. Read the
    # rendered edge to account for rounding on the pixel grid.
    points = []
    for frame in range(15):
        x = round(socket(actor._tap(frame))*2)
        alpha = actor.pose('tap', frame).getchannel('A')
        top = next(y for y in range(alpha.height) if alpha.getpixel((x, y)) >= 128)
        points.append([x, top])
    return points


def render(root):
    sprite(STAR).save(root/'star.png')
    sprite(BERRY).save(root/'berry.png')
    sprite(LETTER).save(root/'letter.png')
    sprite(PLANE).save(root/'plane.png')
    # The clasp springs back up and the larger star contracts into sparks.
    clasp = bunny._clasp(bunny._trick(173), 173)
    spark = seal._trick(194)
    letter = puff._trick(puff.RELEASE)
    plane = magpie._trick(magpie.RELEASE)
    profiles = {}
    for actor, gift, frame, point, socket, projection, wire, greeting in (
        (bunny, 'berry', 173, clasp[:2], ear, 'bunny', 254, False),
        (seal, 'star', 194, (spark.sx, spark.sy), crest, 'seal', 255, True),
        (puff, 'letter', puff.RELEASE, (letter.sx, letter.sy), wool, 'puff', 252, True),
        (magpie, 'plane', magpie.RELEASE, (plane.sx, plane.sy), cap, 'pip', 253, False),
    ):
        profiles[actor.ID] = dict(gift=gift, frame=frame, origin=[round(v*2) for v in point],
                                  catchPoints=contacts(actor, socket), projection=projection,
                                  wireID=wire, greeting=greeting)
        profiles[actor.ID]['world'] = '云朵邮局' if actor in (puff, magpie) else '奶糖和泡泡'
        if gift == 'plane':
            profiles[actor.ID]['directional'] = True
    dump(root/'keepsakes.json', profiles)
