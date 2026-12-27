"""Raw 16×20 portrait, board LCD and Mac output over an isolated PTY."""
import base64
import json
import os
from pathlib import Path
import pty
import select
import struct
import subprocess
import sys
import time

from LightChecks import board, cue, OFF, GOLD
from port import envelope

FIRST = bytes.fromhex("80 02 40 04 20 08 10 10 08 20 07 c0 18 30 20 08 40 04 44 44 "
                      "44 44 40 04 44 24 23 c8 18 30 0f c0 05 40 05 40 0d 60 40 01")
OTHER = bytes(range(40, 80))
SEATS = ((251, 5, 64),)
CROWD = ((1, 1, 10), (2, 2, 31), (251, 5, 52), (252, 5, 79), (253, 6, 99), (254, 5, 118))


def picture(nonce, session, seq, data):
    return envelope(b"P", struct.pack("<BIII", 1, nonce, session, seq)+data)


def show(nonce, session, seq, seats=SEATS, look=0, move=0, pose=0, duration=180):
    data = struct.pack("<BBIIIIBBHH6B", 1, 2, nonce, session, seq, seq, not seats,
                       0, 0, 0, 0, 0, 0, 64, 30, len(seats))
    for actor, role, x in seats:
        style = (look, move, pose, duration) if actor==251 else (16, 0, 0, 180)
        data += struct.pack("<BBBBHHBB", actor, role, *style, x, 30)
    return envelope(b"S", data)


def pixel_set(ram):
    return {(i%128, i//128*8+bit) for i, value in enumerate(ram) for bit in range(8) if value & (1<<bit)}


def expected(bitmap, left=False, x=64):
    return {(x-8+(15-c if left else c), 11+r)
            for r in range(20) for c in range(16) if bitmap[2*r+c//8] & (128>>(c%8))}


def frames(work, lamp):
    prefix = "portrait-lamp" if lamp else "portrait"
    with board(work/("light-board" if lamp else "portrait-board")) as b, \
            (work/(prefix+".tsv")).open("w") as log, (work/(prefix+".bin")).open("wb") as raw:
        sid, seq = 111, 0
        nonce = b.ack.challenge
        print("frame", "ms", "action", "left", "pose", "sequence", "lamp", "ink", sep="\t", file=log)
        def send(action, data=FIRST, seats=SEATS, look=0, move=0, pose=0, duration=180,
                 force=None, lit=False):
            nonlocal seq
            seq += 1
            if seats:
                b.features = (3 if lamp else 0) | (4 if any(a==251 and r==5 for a,r,_ in seats) else 0)
            prefix = picture(nonce, sid, seq, data) if data is not None else b""
            wire = (prefix if force is None else force)
            if lit:
                wire += cue(nonce, sid, seq)
            wire += show(nonce, sid, seq, seats, look, move, pose, duration)
            assert len(wire)<=339
            # Limit each 10 ms slice to 115 bytes, as on a 115200 8N1 link.
            for offset in range(0, 460, 115):
                b.step(wire[offset:offset+115])
            print(raw.tell()//512, b.ms, action, look&1, pose, seq, b.lamp.hex(),
                  sum(x.bit_count() for x in b.lcd), sep="\t", file=log)
            raw.write(b.lcd)
            return pixel_set(b.lcd)

        fallback=send("before-bind", lit=True)
        assert b.lamp==OFF and fallback and fallback!=expected(FIRST)
        assert b.ack.sequence==1 and b.ack.session==sid
        assert send("exact",lit=lamp)==expected(FIRST)
        assert b.lamp==(GOLD if lamp else OFF)
        assert send("mirror",look=1)==expected(FIRST,True)
        assert send("new",OTHER)==expected(OTHER)
        saved=b.lcd
        b.step(picture(nonce,sid,seq+1,FIRST[:-1]))
        b.step(picture(nonce,sid,seq+1,FIRST)[:-13])
        assert b.lcd==saved
        for bad in [lambda:picture(nonce,sid,seq+1,FIRST[:-1]),
                    lambda:picture(nonce,sid,seq+1,FIRST)[:-5]+b"0000\n",
                    lambda:picture(nonce,sid+1,seq+1,FIRST),
                    lambda:picture(nonce+1,sid,seq+1,FIRST),
                    lambda:picture(nonce,sid,seq,FIRST),
                    lambda:b""]:
            assert send("fallback",force=bad())==fallback
        b.step(picture(nonce,sid,seq+1,FIRST))
        for _ in range(11):
            b.step()
        assert send("expired-prefix",None)==fallback
        assert send("replace-again",FIRST)==expected(FIRST)
        old=picture(nonce,sid,seq,FIRST)+show(nonce,sid,seq)
        assert send("replacement",OTHER)==expected(OTHER)
        b.step(old)
        assert pixel_set(b.lcd)==expected(OTHER)
        assert not send("hidden",seats=())
        assert send("resume")==fallback
        assert send("current",OTHER)==expected(OTHER)
        pair=((251,5,35),(254,5,94))
        first=send("bunnies",seats=pair)
        second=send("swap",OTHER,seats=pair)
        assert {p for p in first if p[0]<64}==expected(FIRST,x=35)
        assert {p for p in first if p[0]>64}=={p for p in second if p[0]>64}
        assert send("wrong-role",seats=((251,6,64),))!=expected(FIRST)
        assert send("new-seat")==fallback
        assert send("join-six",seats=CROWD,lit=lamp)
        assert b.lamp==(GOLD if lamp else OFF)
        for left in [0,1]:
            for label,move,n in [("rest",0,180),("tap",5,60),("cheer",25,216),
                                 ("lift",13,12),("carry",10,72),("drop",11,36),
                                 ("yawn",6,48),("nap",8,180),("wake",9,48)]:
                variants=set()
                for logical in range((n*25+59)//60):
                    i=logical*60//25
                    pixels=send(label,seats=CROWD,look=left,move=move,pose=i,duration=n)
                    assert all(0<y<31 for x,y in pixels)
                    custom={(x,y) for x,y in pixels if 44<=x<=60}
                    assert custom
                    variants.add(frozenset(custom))
                assert len(variants)>1, (label, left)
        a=send("pause",look=16,move=25,pose=139,duration=216)
        for _ in range(30):
            assert send("pause",look=16,move=25,pose=139,duration=216)==a
        send("depart",seats=((254,5,64),))
        assert send("rejoin")==fallback
        assert send("before-loss")==expected(FIRST)
        for _ in range(142):
            b.step()
        assert not any(b.lcd) and b.lamp==OFF and b.ack.challenge!=nonce
        nonce,sid=b.ack.challenge,222
        assert send("rebind")==fallback
        assert send("new-portrait",OTHER)==expected(OTHER)
        b.step(old)
        assert pixel_set(b.lcd)==expected(OTHER)
        print("PASS",prefix,seq,"LCD snapshots, raw bits, two replacements, mixed six, moves, pause, hide, loss, replay")


def transport(exe):
    master,slave=pty.openpty()
    try:
        with subprocess.Popen([exe,os.ttyname(slave),"--portrait"],stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE,bufsize=0) as mac:
            try:
                def event():
                    assert select.select([mac.stdout],[],[],3)[0]
                    return mac.stdout.readline()
                def report(kind,cap,nonce,session,seq,a,b):
                    os.write(master,envelope(kind,struct.pack("<BBIIIBB",1,cap,nonce,session,seq,a,b)))
                def read():
                    lines=[]
                    while True:
                        line=b""
                        while not line.endswith(b"\n"):
                            assert select.select([master],[],[],1)[0]
                            line+=os.read(master,1)
                        raw=bytes.fromhex(line[2:-5].decode())
                        assert envelope(line[1:2],raw)==line
                        if line.startswith(b"@S"):
                            nonce,sid,seq=struct.unpack_from("<III",raw,2)
                            for p in lines:
                                assert struct.unpack_from("<III",p[1],1)==(nonce,sid,seq)
                            return nonce,sid,seq,lines
                        lines.append((line[1:2],raw))
                assert event()==b"PORT waiting\n"
                report(b"H",2,79,0,0,1,0)
                nonce,sid,seq,parts=read()
                assert nonce==79 and not parts
                report(b"H",2,79,sid,seq,1,0)
                assert event()==b"PORT connected\n"
                _,_,seq,parts=read()
                assert not parts
                report(b"H",2,79,sid,seq,1,1)
                assert event()==b"TAP\n"  # A legacy board can still request a show.
                report(b"A",4,79,sid,seq,0,1)
                def until(kinds,content=None):
                    for _ in range(10):
                        n,s,q,parts=read()
                        if b"".join(p[0] for p in parts)==kinds and (content is None or parts[0][1][13:]==content):
                            return q
                    raise AssertionError((kinds,parts))
                seq=until(b"P",bytes(range(40)))
                report(b"H",2,79,sid,seq,1,1)
                report(b"A",7,79,sid,seq,0,2)
                until(b"PL",bytes(range(40)))
                mac.stdin.write(b"a")
                until(b"PL",OTHER)
                mac.stdin.write(b"m")
                until(b"L")
                mac.stdin.write(b"ar")
                for _ in range(4):
                    time.sleep(.04)
                until(b"L")
                report(b"H",2,80,0,0,1,0)
                for _ in range(12):
                    n,s,q,parts=read()
                    if n==80:
                        assert s!=sid and not parts
                        break
                else:
                    raise AssertionError("no new Mac binding")
            finally:
                mac.stdin.write(b"q")
                assert mac.wait(timeout=3)==0
            print("PASS PTY, old press, 0x04 and 0x07, Swift row order, invalid size, seat removal, fresh session")
    finally:
        os.close(master)
        os.close(slave)


def native(work, icon, number):
    # Either the asymmetric test silhouette above or just the 40-byte LCD
    # field of an explicitly supplied .trio. No personal images in fixtures.
    assert len(icon)==40 and any(icon)
    samples=[]
    wire=[show(701,23,0)]
    for left in [0,1]:
        for name,move,n in [("rest",0,180),("watch",7,72),("tap",5,60),("cheer",25,216),
                            ("lift",13,12),("carry",10,72),("drop",11,36),("yawn",6,48),
                            ("nap",8,180),("wake",9,48)]:
            for frame in range(n):
                samples.append((left,name,frame))
                seq=len(samples)
                wire.extend((picture(701,23,seq,icon),show(701,23,seq,look=left,move=move,pose=frame,duration=n)))
    result=subprocess.run([work/"probe-replay","--portrait"],input=b"".join(wire),
                          stdout=subprocess.PIPE,check=True).stdout
    assert len(result)==len(samples)*512
    name=f"portrait-native-{number}"
    (work/(name+".bin")).write_bytes(result)
    with (work/(name+".tsv")).open("w") as log:
        print("frame","left","action","pose","ink",sep="\t",file=log)
        for i,(left,action,pose) in enumerate(samples):
            points=pixel_set(result[i*512:(i+1)*512])
            assert points and all(56<=x<=71 and 0<y<31 for x,y in points)
            if action=="rest" and pose==0:
                assert points==expected(icon,bool(left))
            print(i,left,action,pose,len(points),sep="\t",file=log)
    print("PASS",name,len(samples),"native poses, left and right, 10 moves")


if __name__=="__main__":
    root=Path(sys.argv[1])
    frames(root,False)
    frames(root,True)
    transport(root/"light-port")
    native(root,FIRST,0)
    for i,arg in enumerate(sys.argv[2:],1):
        native(root,base64.b64decode(json.loads(Path(arg).read_text())["portrait"],validate=True),i)
