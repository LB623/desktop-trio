"""Build a public source archive and check the separate local ESP32 images."""
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT.parent / "dist"
LOCAL = DIST / "esp32-keyes-local"
PACKAGES = ROOT / ".pio-core/packages"
FRAMEWORK = PACKAGES / "framework-arduinoespressif32"
LAYOUT = {"bootloader.bin": 0x1000, "partitions.bin": 0x8000,
          "boot_app0.bin": 0xe000, "firmware.bin": 0x10000}
CAPACITY = 4 * 1024 * 1024


def checksum(name, data):
    return f"{hashlib.sha256(data).hexdigest()}  {name}\n"


def validate(images):
    # Check the generated table, including its checksum and partition bounds.
    sys.path.insert(0, str(FRAMEWORK / "tools"))
    from gen_esp32part import PartitionTable
    table = PartitionTable.from_binary(images["partitions.bin"])
    table.verify()
    table.verify_size_fits(CAPACITY)
    for filename, name, kind in (("boot_app0.bin", "otadata", (1, 0)),
                                 ("firmware.bin", "app0", (0, 16))):
        part = table.find_by_name(name)
        if not part or (part.type, part.subtype) != kind or part.offset != LAYOUT[filename]:
            raise ValueError(f"分区表不匹配 {name}")
        if not 0 < len(images[filename]) <= part.size:
            raise ValueError(f"分区大小不匹配 {filename}")
    if len(images["boot_app0.bin"]) != 8192:
        raise ValueError("OTA 初始化镜像不完整")
    if len(images["bootloader.bin"]) > 0x7000 or len(images["partitions.bin"]) > 0x1000:
        raise ValueError("引导镜像或分区表过大")
    for name in ("bootloader.bin", "firmware.bin"):
        data = images[name]
        # ESP32 image magic, DIO, 4 MB at 40 MHz, chip ID 0, appended SHA-256.
        if (len(data) < 56 or data[0] != 0xe9 or data[2:4] != b"\x02\x20"
                or data[12:14] != b"\0\0" or data[23] != 1
                or hashlib.sha256(data[:-32]).digest() != data[-32:]):
            raise ValueError(f"镜像格式或校验错误 {name}")


def load_local():
    images = {name: (LOCAL / name).read_bytes() for name in LAYOUT}
    expected = "".join(checksum(name, data) for name, data in images.items())
    if (LOCAL / "SHA256SUMS").read_text() != expected:
        raise ValueError("固件 SHA-256 不匹配，请重新构建")
    validate(images)
    return images


def collect():
    # Ask PlatformIO for the very same upload map it generated for this target.
    raw = subprocess.check_output([sys.executable, "-m", "platformio", "project",
                                   "metadata", "-e", "keyes", "--json-output"], cwd=ROOT)
    cfg = json.loads(raw)["keyes"]
    extra = cfg["extra"]
    files = {Path(v["path"]): int(v["offset"], 0) for v in extra["flash_images"]}
    files[Path(cfg["prog_path"]).with_suffix(".bin")] = int(extra["application_offset"], 0)
    if len(files) != len(LAYOUT) or {p.name: off for p, off in files.items()} != LAYOUT:
        raise ValueError("PlatformIO 生成的写入地址与这款 ESP32 不符")
    images = {p.name: p.read_bytes() for p in files}
    validate(images)
    LOCAL.mkdir(parents=True, exist_ok=True)
    for name, offset in LAYOUT.items():
        (LOCAL / name).write_bytes(images[name])
        print(f"{offset:#07x}  {len(images[name]):7}  {name}")
    sums = "".join(checksum(name, images[name]) for name in LAYOUT)
    (LOCAL / "SHA256SUMS").write_text(sums)
    load_local()
    print("本地固件", LOCAL)
    print(sums, end="")


def source_package():
    # Explicit inputs keep cached dependencies, flash backups and binaries out.
    files = [ROOT.parent / "LICENSE", ROOT.parent / "ARTWORK.md"]
    files += [ROOT / name for name in (".gitignore", "platformio.ini", "build.sh",
                                       "固件说明.md", "PROTOCOL.md", "tools/firmware.py", "tools/flash.py",
                                       "tools/probe.py", "tools/virtual.py", "Tests/BoardFilm.cpp",
                                       "tools/palm.py", "Tests/LightBoard.cpp", "Tests/fakes/Board.h",
                                       "Tests/VirtualBus.h", "Tests/fakes/Arduino.h", "Tests/fakes/Wire.h")]
    files += sorted((ROOT / "include").glob("*.h")) + sorted((ROOT / "src").glob("*.cpp"))
    files.append(ROOT / "src" / "Friends.inc")
    output = DIST / "desktop-trio-esp32-keyes-source.zip"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        for path in files:
            info = zipfile.ZipInfo("desktop-trio-esp32-keyes/" + path.relative_to(ROOT.parent).as_posix())
            info.external_attr = (0o100755 if path.name == "build.sh" else 0o100644) << 16
            archive.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    output.write_bytes(buf.getvalue())
    digest = checksum(output.name, output.read_bytes())
    output.with_suffix(".zip.sha256").write_text(digest)
    print("源码包", output)
    print(digest, end="")


if __name__ == "__main__":
    collect()
    source_package()
