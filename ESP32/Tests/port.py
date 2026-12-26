"""Run the actual Swift transport against a private pseudoterminal."""
import binascii
import os
import pty
import select
import struct
import subprocess
import sys
import time


def envelope(kind, payload):
    checksum = binascii.crc_hqx(kind + payload, 0xffff)
    return b'@'+kind+payload.hex().upper().encode()+b'%04X\n'%checksum


def check(exe):
    master, slave = pty.openpty()
    path=os.ttyname(slave)
    process = subprocess.Popen([exe,path],stdout=subprocess.PIPE,bufsize=0)
    try:
        def event():
            assert select.select([process.stdout],[],[],2)[0], 'no Swift event'
            return process.stdout.readline().decode().strip()

        def hello(nonce, session=0, seq=0, display=1, press=0, art=2):
            raw=struct.pack('<BBIIIBB',1,art,nonce,session,seq,display,press)
            return envelope(b'H',raw)

        def read(nonce):
            end=time.monotonic()+2
            while time.monotonic()<end:
                body=bytearray()
                while not body.endswith(b'\n'):
                    assert select.select([master],[],[],0.5)[0], 'no snapshot'
                    byte=os.read(master,1)
                    # A timeout may interrupt a write mid-line. Like the
                    # firmware, resynchronize on a new start byte.
                    if byte==b'@':
                        body.clear()
                    body+=byte
                    assert len(body)<=187
                assert body.startswith(b'@S')
                payload=bytes.fromhex(body[2:-5].decode())
                assert body==envelope(b'S',payload)
                version,art,challenge,session,seq,tick=struct.unpack_from('<BBIIII',payload)
                if challenge!=nonce:
                    continue
                assert version==1 and art==2 and session and tick
                assert len(payload)==50 and payload[29]==2 and payload[30]==9 and payload[40]==4
                return session,seq
            raise RuntimeError('no current session')

        assert event()=='STATE waiting'
        os.write(master,b'ESP boot\n@H000000\n'+hello(91)[:-7]+b'000000\n')
        assert not select.select([master],[],[],0.15)[0], 'sent before identification'
        os.write(master,hello(92,art=1))
        assert event()=='STATE mismatch'
        assert not select.select([master],[],[],0.08)[0]
        ok=hello(93)
        os.write(master,ok[:8])
        time.sleep(0.05)
        os.write(master,ok[8:])
        assert event()=='STATE waiting'
        session,seq=read(93)
        os.write(master,hello(93,session,seq,display=0,press=6))
        assert event()=='STATE noLCD'
        os.write(master,hello(93,session,seq,display=2,press=6))
        assert event()=='STATE busError'
        os.write(master,hello(93,session,seq,press=6))
        assert event()=='STATE connected'
        _,current=read(93)
        os.write(master,hello(93,session,current,press=7)*2)
        assert event()=='PRESS'
        os.write(master,hello(93,session,seq,press=6)+hello(93,session,current,press=6)
                 +hello(93,session,current,press=7))
        assert not select.select([process.stdout],[],[],0.12)[0]
        # Leave the port open while the board vanishes. Old acknowledgements
        # and button counts must not be replayed by the newly booted board.
        assert event()=='STATE waiting'
        os.write(master,hello(155))
        second,sequence=read(155)
        assert second!=session and sequence==1
        os.write(master,hello(155,second,sequence,press=255))
        assert event()=='STATE connected'
        os.write(master,hello(155,second,sequence,press=0))
        assert event()=='PRESS'
        assert not select.select([process.stdout],[],[],0.12)[0]
        # Close the actual host endpoint and recreate that port. Do not send
        # a single byte of the old link's queued data to the new session.
        os.close(slave)
        slave=None
        os.close(master)
        master=None
        assert event()=='STATE missing'
        master,slave=pty.openpty()
        assert os.ttyname(slave)==path, 'test PTY name was not recycled'
        assert event()=='STATE waiting'
        assert not select.select([master],[],[],0.15)[0], 'wrote stale snapshot'
        os.write(master,hello(172))
        third,sequence=read(172)
        assert third not in (session,second) and sequence==1
        os.write(master,hello(172,third,sequence))
        assert event()=='STATE connected'
        assert not select.select([process.stdout],[],[],0.08)[0], 'replayed old button'
        print('PASS pseudo-USB, silence before hello, display faults, split handshake, '
              'button once, timeout, actual PTY replacement and fresh session')
    finally:
        process.terminate()
        process.wait(timeout=3)
        if master is not None:
            os.close(master)
        if slave is not None:
            os.close(slave)


if __name__=='__main__':
    check(sys.argv[1])
