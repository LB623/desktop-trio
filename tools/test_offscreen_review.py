"""Use only disposable stage fixtures, never a real review or desktop application."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


TOOL = Path(__file__).resolve().with_name("offscreen_review.py")


class Cleanup(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=TOOL.parents[1], prefix=".review-test-")
        self.addCleanup(temp.cleanup)
        self.stage = Path(temp.name)
        (self.stage / "Tests").mkdir()
        self.build = self.stage / "fixture.bin"
        self.build.write_bytes(b"test build")
        self.review = self.stage / "Review"
        self.scratch = self.review / "过程"
        self.report = self.scratch / "前端监察总监复审.md"

    def command(self, action, *args, succeeds=True):
        result = subprocess.run([sys.executable, TOOL, action, *args], cwd=self.stage,
                                capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, succeeds, result.stderr or result.stdout)
        return result.stdout.strip()

    def prepare(self):
        work = Path(self.command("work", "desk-film"))
        self.raw = work / "clip.mkv"
        self.raw.write_bytes(b"fixture")
        self.preview = work / "edit.mp4"
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "lavfi", "-i",
                        "color=s=64x64:r=60", "-frames:v", "12", self.preview], check=True)
        self.inputs = (self.build, self.preview)

    def sign_fixture(self):
        stamp = self.command("stamp", *self.inputs)
        self.report.write_text(f"# 离屏复审通过\n{stamp}\n测试夹具 [最终预览](最终预览.mp4)\n")

    def retained(self):
        self.command("approve", *self.inputs, succeeds=False)
        self.assertEqual(self.raw.read_bytes(), b"fixture")
        self.assertFalse(list(self.review.glob("已通过-*")))

    def test_publish_only_two_exact_files(self):
        self.prepare()
        other = self.review / "historical.mkv"
        other.write_bytes(b"keep")
        self.sign_fixture()
        expected = {"最终预览.mp4": self.preview.read_bytes(), self.report.name: self.report.read_bytes()}
        self.command("approve", *self.inputs)
        self.command("approve", *self.inputs)
        self.assertFalse(self.scratch.exists())
        dest, = self.review.glob("已通过-*")
        self.assertEqual({p.name: p.read_bytes() for p in dest.iterdir()}, expected)
        self.assertEqual(other.read_bytes(), b"keep")

    def test_pending_returned_and_stale_reviews(self):
        self.prepare()
        self.retained()
        self.sign_fixture()
        self.report.write_text(self.report.read_text().replace("离屏复审通过", "退回复测"))
        self.retained()
        self.sign_fixture()
        self.command("work", "repeat")
        self.retained()
        self.sign_fixture()
        self.build.write_bytes(b"rebuild")
        self.retained()
        self.sign_fixture()
        self.preview.write_bytes(b"bad video")
        self.retained()
        self.sign_fixture()
        self.retained()

    def test_unusable_report_or_unexpected_files(self):
        self.prepare()
        self.sign_fixture()
        self.report.write_text(self.report.read_text() + "[帧](tmp.png)")
        self.retained()
        self.sign_fixture()
        (self.scratch / "source.swift").touch()
        self.retained()

    def test_link_outside_batch(self):
        self.prepare()
        self.sign_fixture()
        (self.scratch / "link").symlink_to(self.stage / "Tests")
        self.retained()

    def test_do_not_claim_foreign_directory(self):
        self.scratch.mkdir(parents=True)
        self.command("work", "desk-film", succeeds=False)
        self.assertFalse(list(self.scratch.iterdir()))

    def test_parallel_starts(self):
        with ThreadPoolExecutor(max_workers=6) as pool:
            paths = list(pool.map(lambda _: Path(self.command("work", "test")), range(12)))
        self.assertEqual(len(set(paths)), 12)
        self.assertTrue(all(p.is_dir() and p.parent == self.scratch for p in paths))


if __name__ == "__main__":
    unittest.main()
