"""Store offscreen work together and publish the two approved deliverables."""
import argparse
import fcntl
import hashlib
import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import tempfile
import uuid


def require(ok, reason):
    if not ok:
        raise SystemExit(reason)


def digest(file):
    h = hashlib.sha256()
    with file.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    parser = argparse.ArgumentParser(description="在对应阶段的根目录执行离屏测试与签核")
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("work").add_argument("prefix")
    for action in ("stamp", "approve"):
        cmd = commands.add_parser(action)
        cmd.add_argument("build", type=Path)
        cmd.add_argument("preview", type=Path)
    args = parser.parse_args()

    stage = Path.cwd()
    require(stage.parent == Path(__file__).resolve().parents[1] and (stage / "Tests").is_dir(),
            "请在本项目的阶段目录内运行")
    # Parallel test scripts may start together. Lock only for the short-lived CLI call.
    lock = os.open(stage, os.O_RDONLY)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX)
        review_stage(stage, args)
    finally:
        os.close(lock)


def review_stage(stage, args):
    review = stage / "Review"
    scratch = review / "过程"
    marker = scratch / ".offscreen-run"
    require(not any(p.is_symlink() for p in (review, scratch, marker)), "审查路径不能是软链接")

    if args.action == "work":
        require(re.fullmatch(r"[a-zA-Z0-9_-]+", args.prefix), "测试名不能含路径")
        review.mkdir(exist_ok=True)
        if not scratch.exists():
            scratch.mkdir(mode=0o700)
            marker.touch(exist_ok=False)
        else:
            require(marker.is_file() and re.fullmatch("[0-9a-f]{32}", marker.read_text().strip()),
                    "该目录缺少有效的离屏批次标记，已保留")
        # A new test invalidates any previous approval, even for the same build.
        marker.write_text(uuid.uuid4().hex + "\n")
        print(tempfile.mkdtemp(prefix=args.prefix + ".", dir=scratch))
        return
    elif not scratch.exists():
        require(args.action == "approve", "没有待复审的离屏批次")
        print("没有待清理的离屏批次")
        return

    require(marker.is_file(), "该目录缺少离屏批次标记，已保留")
    run = marker.read_text().strip()
    require(re.fullmatch("[0-9a-f]{32}", run), "离屏批次标记无效")
    build = args.build.resolve(strict=True)
    require(build.parent == stage, "构建产物应在本阶段根目录")
    if build.suffix == ".app":
        contents = build / "Contents"
        with (contents / "Info.plist").open("rb") as info:
            binary = plistlib.load(info)["CFBundleExecutable"]
        build = contents / "MacOS" / binary
    preview = args.preview.resolve(strict=True)
    require(preview.is_relative_to(scratch) and preview.suffix == ".mp4", "请选择本轮的最终 MP4")
    program_hash, preview_hash = digest(build), digest(preview)
    stamp = f"离屏批次 {run}\n程序 SHA-256 {program_hash}\n预览 SHA-256 {preview_hash}"
    if args.action == "stamp":
        print(stamp)
        return

    report = scratch / "前端监察总监复审.md"
    require(report.is_file() and not report.is_symlink(), "缺少独立复审报告")
    report_hash = digest(report)
    text = report.read_text()
    header = "# 离屏复审通过\n" + stamp + "\n"
    require(text.startswith(header) and text[len(header):].strip(), "未签核本轮程序和预览，保留过程文件")
    require(all(target == "最终预览.mp4" or target.startswith(("#", "https://"))
                for target in re.findall(r"\]\(([^)]+)\)", text)), "报告中有清理后可能失效的链接")
    for item in scratch.rglob("*"):
        require(not item.is_symlink() and item.suffix.lower() not in {".swift", ".py", ".sh", ".app"},
                f"过程目录发现链接、源码或应用，保留现场 {item}")
    # Decode the complete preview before removing any material needed to rebuild it.
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-abort_on", "empty_output",
                    "-i", str(preview), "-map", "0:v:0", "-f", "null", "-"], check=True)
    dest = review / ("已通过-" + run)
    require(not dest.is_symlink() and not dest.exists(), "交付路径已被占用，保留现场")
    staging = Path(tempfile.mkdtemp(prefix=".publish-", dir=scratch))
    for src, name, expected in ((preview, "最终预览.mp4", preview_hash), (report, report.name, report_hash)):
        target = staging / name
        with src.open("rb") as inp, target.open("xb") as out:
            shutil.copyfileobj(inp, out)
            out.flush()
            os.fsync(out.fileno())
        require(not target.is_symlink() and digest(src) == digest(target) == expected, f"交付复核失败 {name}")
    require(marker.read_text().strip() == run and scratch.resolve() == scratch and digest(build) == program_hash,
            "离屏目录或构建已变化")
    staging.rename(dest)
    shutil.rmtree(scratch)
    print(f"本轮过程文件已清理，预览和复审报告在 {dest}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as error:
        raise SystemExit(f"离屏流程未完成，请检查 {error}")
