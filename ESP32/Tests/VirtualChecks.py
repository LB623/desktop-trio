"""Check the virtual terminal against actual display RAM, with no device lookup."""
from pathlib import Path
import os
import re
import struct
import sys
import unicodedata
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import virtual


def terminal(sim, ram, wide, display=virtual.view):
    cols, lines = (132, 23) if wide else (68, 15)
    with patch.object(virtual.shutil, "get_terminal_size", return_value=(cols, lines)):
        view = display(sim, ram, True)
    text = re.sub(r"\033\[[;0-9]*[mK]", "", view).splitlines()
    assert len(text) < lines
    assert all(sum(1 + (unicodedata.east_asian_width(c) in "FW") for c in line) < cols
               for line in text)
    # Decode the actual glyphs using LCD coordinates, independent of rows().
    for y in range(32):
        for x in range(128):
            if wide:
                symbol = text[1+y//2][2+x]
                ink = symbol in ("▄█" if y%2 else "▀█")
            else:
                dots = ord(text[1+y//4][2+x//2]) - 0x2800
                ink = (dots >> ((0, 1, 2, 6), (3, 4, 5, 7))[x%2][y%4]) & 1
            assert ink == (ram[y//8*128+x] >> (y%8)) & 1


def check(sim, out):
    frames = []
    with (out / "virtual.tsv").open("w") as log:
        print("frame", "key", "session", "ack", "presses", "ink", sep="\t", file=log)
        for i in range(600):
            key = virtual.TOUR.get(i)
            if key:
                sim.control(key)
            ram = sim.step()
            for wide in (False, True):
                terminal(sim, ram, wide)
            h = sim.status
            print(i, key or "-", h.session, h.sequence, h.presses,
                  sum(x.bit_count() for x in ram), sep="\t", file=log)
            frames.append(ram)
    (out / "virtual.bin").write_bytes(b"".join(frames))
    usb = frames[0]
    assert usb[0] == usb[127] == 63 and usb[384] == usb[511] == 252
    assert frames[22] == bytes(x ^ 255 for x in usb)
    assert len(set(frames[68:111])) > 36
    assert len(set(frames[168:193])) == 1 and len(set(frames[193:247])) > 12
    assert frames[246] != frames[248] and len(set(frames[270:312])) > 10
    assert all(any(frames[350][x::128]) for x in (21, 64, 106))
    assert all(map(any, frames[:397])) and not any(map(any, frames[397:421]))
    assert all(map(any, frames[421:540])) and len(set(frames[440:540])) >= 60
    assert all(not any(frames[421][x::128]) for x in range(128) if abs(x-64) > 10)
    assert not any(map(any, frames[540:562])) and all(map(any, frames[562:]))
    assert sim.status.presses == 2 and sim.session == sim.status.session == 2
    print("PASS 600 LCD frames, 4,915,200 terminal dots, boot, invert, interrupt, pause, outfit,"
          " nap, roster, link loss and recovery, hide and resume")
    for key in "0pzh":
        sim.control(key)
    for wide in (False, True):
        terminal(sim, sim.step(), wide)
    for key in "hpz3b":
        sim.control(key)
    assert sim.roster == virtual.CAST[2:]
    awake = [sim.step() for _ in range(150)]
    assert all(map(any, awake)) and len(set(awake)) > 35
    sim.control("z")
    sleeping = [sim.step() for _ in range(1500)]
    assert all(map(any, sleeping)) and len(set(sleeping[50:])) > 1
    sim.control("p")
    frozen = [sim.step() for _ in range(1500)]
    assert len(set(frozen[1:])) == 1 and any(frozen[1])
    payload = bytes.fromhex(sim.packet()[2:-5].decode())
    assert struct.unpack_from("<BBBBB", payload, 29) == (1, 255, 6, 16, 8)
    print("PASS seal trick, 60 simulated seconds asleep + 60 paused, retained actor and action")


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        raise SystemExit("Run Tests/check.sh without Python optimization")
    target = Path(sys.argv[1]).resolve()
    os.environ["TMPDIR"] = str(target)
    with virtual.board() as chip, patch.object(virtual.probe, "port", side_effect=AssertionError), \
            patch.object(os, "listdir", side_effect=AssertionError):
        check(virtual.Preview(chip), target)
