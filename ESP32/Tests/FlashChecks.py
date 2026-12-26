"""Run flash.py's CLI against memory. Optional --esptool takes tool-esptoolpy/."""
import argparse
from contextlib import redirect_stderr, redirect_stdout
import hashlib
import io
from pathlib import Path
import struct
import sys
import tempfile
from types import ModuleType, SimpleNamespace
from unittest.mock import patch
import zlib

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import firmware
import flash

PORT = "/dev/virtual-offline-only"
PROGRAM = ["--port", PORT, "--confirm", "ESP32"]
INSPECT = ["--port", PORT, "--inspect"]
BACKUP = ["--port", PORT, "--backup-only"]
ORIGINAL = bytes(range(256)) * 16384
OFFSETS = [0x1000, 0x8000, 0xe000, 0x10000]


def fixtures():
    # Synthetic, non-executable test data with ESP32 headers and partition MD5.
    def image(tag):
        data = b"\xe9\x01\x02\x20" + bytes(19) + b"\x01"
        data += struct.pack("<II", 0x3ffb0000, 16) + bytes([tag])*16
        data += bytes(15) + b"\xef"
        return data + hashlib.sha256(data).digest()

    table = struct.pack("<2sBBII16sI", b"\xaaP", 1, 0, 0xe000, 8192, b"otadata", 0)
    table += struct.pack("<2sBBII16sI", b"\xaaP", 0, 16, 0x10000, 0x140000, b"app0", 0)
    table += b"\xeb\xeb" + b"\xff"*14 + hashlib.md5(table).digest()
    return {"bootloader.bin": image(1), "partitions.bin": table.ljust(3072, b"\xff"),
            "boot_app0.bin": b"\xff"*8192, "firmware.bin": image(2)}


IMAGES = fixtures()
RANGES = [(offset, len(data)) for offset, data in zip(OFFSETS, IMAGES.values())]


class VirtualPort(type(Path())):
    # The parser sees a device name. Neither method consults /dev.
    def resolve(self):
        return self

    def is_char_device(self):
        return str(self) == PORT


class Unplugged(OSError):
    pass


class Board:
    IS_STUB = False
    IMAGE_CHIP_ID = 0
    BOOTLOADER_FLASH_OFFSET = 0x1000
    FLASH_SECTOR_SIZE = 4096
    FLASH_WRITE_SIZE = 256
    WRITE_FLASH_ATTEMPTS = 2

    def __init__(self, case):
        self.case = case
        self.CHIP_NAME = "ESP32-S3" if case == "chip" else "ESP32"
        self.secure_download_mode = case == "secure"
        self.memory = bytearray(ORIGINAL)
        self.opens = self.closes = self.resets = 0
        self.reads, self.writes = [], []

    def detect(self, port):
        self.opens += 1
        assert port == PORT and self.opens == 1
        if self.case == "identify":
            raise Unplugged("no chip")
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.closes += 1

    def get_secure_boot_enabled(self):
        return self.case == "boot"

    def get_flash_encryption_enabled(self):
        return self.case == "encrypted"

    def get_encrypted_download_disabled(self):
        return False

    def get_major_chip_version(self):
        return 3

    def run_stub(self):
        assert self.case not in ("chip", "secure", "boot", "encrypted")
        self.IS_STUB = True
        return self

    def change_baud(self, baud):
        assert self.IS_STUB and baud == 460800

    def flash_id(self):
        if self.case == "unknown":
            return 0
        return 0x170000 if self.case == "size" else 0x160000

    def flash_set_parameters(self, size):
        assert size == len(ORIGINAL) and self.case not in ("inspect", "size", "unknown")

    def read_flash(self, address, size, progress_fn=None):
        self.reads.append((address, size))
        if address == 0:
            assert progress_fn and size == len(ORIGINAL)
            for n in range(0, size+1, 4096):
                progress_fn(n, size)
                if self.case == "lost" and n == size//2:
                    raise Unplugged("lost connection during backup")
            progress_fn(size, size)
        else:
            assert progress_fn is None
        data = bytes(self.memory[address:address+size])
        if self.case == "short" and not address:
            return data[:-1]
        if self.case == "corrupt" and address == OFFSETS[-1]:
            return data[:-1] + bytes([data[-1] ^ 1])
        return data

    def flash_defl_begin(self, size, packed, address):
        if not self.writes:
            # The verified backup must already exist before the first erase.
            backup, = (flash.ROOT / ".backups").glob("*.bin")
            assert backup.parent.stat().st_mode & 0o777 == 0o700
            assert backup.stat().st_mode & 0o777 == 0o600
            assert backup.read_bytes() == ORIGINAL
            assert backup.with_suffix(".bin.sha256").read_text() == firmware.checksum(backup.name, ORIGINAL)
        self.writes.append((address, size))
        self.offset = address
        self.inflate = zlib.decompressobj()
        return (packed + self.FLASH_WRITE_SIZE - 1) // self.FLASH_WRITE_SIZE

    def flash_defl_block(self, block, seq, timeout=None):
        if self.case == "unplug" and self.offset == OFFSETS[1]:
            raise Unplugged("lost board")
        data = self.inflate.decompress(block)
        self.memory[self.offset:self.offset+len(data)] = data
        self.offset += len(data)

    def read_reg(self, reg, timeout):
        assert self.inflate.eof

    def flash_md5sum(self, address, size):
        return hashlib.md5(self.memory[address:address+size]).hexdigest()

    def flash_begin(self, size, address):
        assert size == address == 0

    def flash_defl_finish(self, reboot):
        assert not reboot

    def hard_reset(self):
        if self.case in ("inspect", "backup"):
            assert not self.writes and len(self.reads) == int(self.case == "backup")
        else:
            assert self.reads[1:] == RANGES and self.case == "ok"
        self.resets += 1


def write_fake(board, args):
    assert args.compress and not args.force and not args.erase_all
    for offset, f in args.addr_filename:
        data = f.read()
        packed = zlib.compress(data)
        board.flash_defl_begin(len(data), len(packed), offset)
        board.flash_defl_block(packed, 0)


def load_tool(directory):
    if not directory:
        firmware.validate = lambda images: None  # Third-party partition parser unavailable.
        return SimpleNamespace(__version__="4.9.fake", write_flash=write_fake,
                               detect_flash_size=lambda b: {0x160000:"4MB", 0x170000:"8MB"}.get(b.flash_id()))
    # No pyserial import, enumeration or transport. Only use esptool's codec,
    # size detection and writer, with our own detect_chip in both modes.
    serial = sys.modules["serial"] = ModuleType("serial", "offline")
    serial.SerialException = Unplugged
    serial.tools = sys.modules["serial.tools"] = ModuleType("serial.tools")
    serial.tools.list_ports = sys.modules["serial.tools.list_ports"] = ModuleType("serial.tools.list_ports")
    sys.path[:0] = [str(directory), str(directory / "_contrib")]
    import esptool
    assert Path(esptool.__file__).resolve().parent == directory / "esptool"
    assert esptool.__version__.startswith("4.9.")
    firmware.FRAMEWORK = directory.parent / "framework-arduinoespressif32"
    return SimpleNamespace(__version__=esptool.__version__, write_flash=esptool.write_flash,
                           detect_flash_size=esptool.detect_flash_size)


def check(work, tool):
    flash.Path = VirtualPort
    firmware.LOCAL = work
    for name, data in IMAGES.items():
        (work / name).write_bytes(data)
    manifest = work / "SHA256SUMS"
    manifest.write_text("damaged")

    def run(case, args=PROGRAM, error=None, message=""):
        board = Board(case)
        flash.ROOT = work / case
        flash.ROOT.mkdir(exist_ok=True)
        tool.detect_chip = board.detect
        log = io.StringIO()
        with patch.object(sys, "argv", ["flash.py", *args]), patch.object(sys, "path", sys.path[:]), \
                patch.dict(sys.modules, esptool=tool), redirect_stdout(log), redirect_stderr(log):
            try:
                flash.main()
            except (SystemExit, ValueError, Unplugged) as exc:
                assert type(exc) is error and message in str(exc), (case, exc, log.getvalue())
            else:
                assert error is None, (case, log.getvalue())
        assert board.opens == int(case not in ("reject", "checksum", "verify"))
        assert board.closes == board.opens - int(case == "identify")
        assert board.resets == int(case in ("ok", "inspect", "backup"))
        result = log.getvalue()
        if args in (INSPECT, BACKUP) and error:
            assert "本次操作未写入 Flash" in result and "重新上电" in result
        complete = case in ("ok", "backup", "unplug", "corrupt")
        assert ("备份校验 100%" in result) == complete, (case, result)
        steps = [int(line.split()[1][:-1]) for line in result.splitlines() if line.startswith("备份读取 ")]
        if board.reads:
            assert steps == list(range(10, 60 if case == "lost" else 100, 10)), steps
            assert " / 4096 KiB" in result
        else:
            assert not steps
        if case == "inspect":
            assert "原版 ESP32 · 4 MiB Flash" in result and not (flash.ROOT / ".backups").exists()
        if case == "backup":
            saved, = flash.ROOT.glob(".backups/*.bin")
            assert saved.read_bytes() == ORIGINAL and not board.writes
            assert saved.with_suffix(".bin.sha256").read_text() == firmware.checksum(saved.name, ORIGINAL)
            assert board.memory == ORIGINAL and "未写入 Flash" in result
            return
        if case in ("unplug", "corrupt", "ok"):
            assert board.WRITE_FLASH_ATTEMPTS == 1
            assert board.writes == (RANGES[:2] if case == "unplug" else RANGES)
            assert board.reads == [(0, len(ORIGINAL))] + ([] if case == "unplug" else RANGES)
            expected = bytearray(ORIGINAL)
            for address, data in zip(OFFSETS[:1] if case == "unplug" else OFFSETS, IMAGES.values()):
                expected[address:address+len(data)] = data
            assert board.memory == expected
            if case != "ok":
                assert "保留原备份" in log.getvalue()
        else:
            assert not board.writes and board.memory == ORIGINAL
            assert board.reads == ([(0, len(ORIGINAL))] if case in ("short", "disk", "lost") else [])
            assert len(list(flash.ROOT.glob(".backups/*.bin"))) == int(case == "disk")
            assert not list(flash.ROOT.glob(".backups/*.sha256"))

    for args in ([], PROGRAM[:2], PROGRAM[2:], [*PROGRAM, "--verify"], ["--verify", *PROGRAM[:2]],
                 ["--backup-only"], ["--inspect"], [*INSPECT, "--backup-only"], [*INSPECT, "--verify"],
                 [*PROGRAM, "--inspect"], [*PROGRAM, "--backup-only"], [*PROGRAM[:2], "--ins"],
                 [*PROGRAM[:3], "wrong"], ["--port", "not-a-device", *PROGRAM[2:]]):
        run("reject", args, SystemExit, "2")
    run("checksum", error=ValueError, message="SHA-256")
    # Neither read-only command requires working images or a valid manifest.
    run("inspect", INSPECT)
    run("backup", BACKUP)
    run("lost", BACKUP, Unplugged, "lost connection")
    run("unknown", INSPECT, ValueError, "未知")
    run("size", INSPECT, ValueError, "8MB")
    run("chip", INSPECT, ValueError, "ESP32-S3")
    manifest.write_text("".join(firmware.checksum(name, data) for name, data in IMAGES.items()))
    run("verify", ["--verify"])
    run("identify", error=Unplugged, message="no chip")
    for case, message in [("chip", "ESP32-S3"), ("secure", "安全下载"), ("boot", "安全启动"),
                          ("encrypted", "加密"), ("size", "4 MiB"), ("short", "备份读取不完整"),
                          ("corrupt", "firmware.bin 回读不一致")]:
        run(case, error=ValueError, message=message)
    read = Path.read_bytes

    def damaged_backup(path):
        data = read(path)
        return data[:-1] if path.parent.name == ".backups" else data

    with patch.object(Path, "read_bytes", damaged_backup):
        run("disk", error=ValueError, message="备份文件回读不一致")
    # Exercise a timestamp collision with both an existing backup and a
    # checksum left alone. Neither case may overwrite the existing file.
    fixed=flash.datetime(2026, 1, 2, 3, 4, 5, tzinfo=flash.timezone.utc)
    with patch.object(flash, "datetime", SimpleNamespace(now=lambda tz: fixed)):
        for suffix in (".bin", ".bin.sha256"):
            flash.ROOT = work / ("exists"+suffix)
            directory = flash.ROOT / ".backups"
            directory.mkdir(parents=True)
            kept = directory / ("esp32-20260102T030405000000Z"+suffix)
            kept.write_bytes(b"keep")
            board = Board("exists")
            tool.detect_chip = board.detect
            log = io.StringIO()
            with redirect_stdout(log):
                try:
                    flash.connect(tool, PORT, inspect=False, images=IMAGES)
                except FileExistsError:
                    pass
                else:
                    raise AssertionError("existing backup accepted")
            assert kept.read_bytes()==b"keep" and not board.writes and board.memory==ORIGINAL
            assert "100%" not in log.getvalue() and board.closes==1
    run("unplug", error=Unplugged, message="lost board")
    run("ok")
    print(f"PASS {tool.__version__} offline CLI, reject, checksum, verify, inspect, backup-only, progress, chip/security/size, "
          "short and corrupt backups, disconnect without retry, corrupt readback, "
          "0x1000/0x8000/0xe000/0x10000 and reset")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--esptool", type=Path, help="PlatformIO packages/tool-esptoolpy directory")
    args = parser.parse_args()
    work = args.work.resolve()
    if not __debug__ or not work.is_dir() or not any(p.parts[-2:] == ("Review", "过程") for p in work.parents):
        parser.error("Run without -O and provide an offscreen_review.py work directory")
    check(Path(tempfile.mkdtemp(prefix="flash-", dir=work)), load_tool(args.esptool and args.esptool.resolve()))
