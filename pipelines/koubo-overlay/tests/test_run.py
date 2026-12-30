from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DEMO = HERE / "examples" / "demo.json"


def run(*args):
    return subprocess.run([sys.executable, str(HERE / "run.py"), *map(str, args)],
                          capture_output=True, text=True, cwd=HERE)


@unittest.skipIf(sys.version_info < (3, 10), "pipeline requires Python 3.10 or later")
class RunValidateTests(unittest.TestCase):
    def test_validate_demo(self):
        r = run("validate", "--config", DEMO)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("156", r.stdout)
        self.assertIn("open\ttalking_head\t0-78", r.stdout)

    def test_validate_rejects_unconfirmed_number(self):
        import json
        data = json.loads(DEMO.read_text(encoding="utf-8"))
        data["callouts"][0]["elements"].append({"type": "line", "text": "立省¥17"})
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            r = run("validate", "--config", p)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("17", r.stderr)

    def test_render_refuses_existing_outputs_and_media(self):
        with tempfile.TemporaryDirectory() as d:
            for work in (Path(d), Path(d) / "old"):
                work.mkdir(exist_ok=True)
                original = work / "base.mp4"
                original.write_bytes(b"keep")
                r = run("render", "--config", DEMO, "--work", work, "--media-root", d, "--font-dir", d)
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("空目录", r.stderr)
                self.assertEqual(original.read_bytes(), b"keep")

    def test_protect_qa_output_links(self):
        import os
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "keep"
            src.write_bytes(b"keep")
            for link in (os.link, os.symlink):
                dest = Path(d) / "qa_report.json"
                link(src, dest)
                r = run("qa", "--config", DEMO, "--work", d, "--media-root", d)
                self.assertIn("拒绝覆盖链接", r.stderr)
                dest.unlink()
            self.assertEqual(src.read_bytes(), b"keep")

    def test_reserved_output(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            data = json.loads(DEMO.read_text())
            data["name"] = "BASE"
            path = Path(d) / "input.json"
            path.write_text(json.dumps(data))
            r = run("validate", "--config", path)
            self.assertIn("reserved", r.stderr)

    def test_render_requires_media_root(self):
        with tempfile.TemporaryDirectory() as d:
            r = run("render", "--config", DEMO, "--work", Path(d) / "work", "--font-dir", d)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--media-root", r.stderr)

    def test_output_inside_template_is_rejected(self):
        r = run("overlay", "--config", DEMO, "--work", HERE / "work-test", "--font-dir", "/nonexistent")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("输出目录必须在仓库之外", r.stderr)
        self.assertFalse((HERE / "work-test").exists())

    def test_qa_requires_media_root(self):
        with tempfile.TemporaryDirectory() as d:
            r = run("qa", "--config", DEMO, "--work", Path(d) / "work")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--media-root", r.stderr)

    def test_qa_fails_when_video_is_missing(self):
        import importlib.util
        missing = [name for name in ("numpy", "PIL") if importlib.util.find_spec(name) is None]
        if missing:
            self.skipTest("QA dependencies missing: " + ", ".join(missing))
        with tempfile.TemporaryDirectory() as d:
            r = run("qa", "--config", DEMO, "--work", Path(d) / "work", "--media-root", d, "--skip-asr")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("rendered video not found", r.stderr)

    def test_qa_output_inside_template_is_rejected(self):
        r = run("qa", "--config", DEMO, "--work", HERE / "work-test", "--media-root", "/tmp")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("输出目录必须在仓库之外", r.stderr)
        self.assertFalse((HERE / "work-test").exists())

    def test_output_elsewhere_inside_repo_is_rejected(self):
        repo = HERE.parents[1]
        targets = [repo / "review-work-probe", HERE / ".." / ".." / "review-work-probe", repo]
        for target in targets:
            with self.subTest(target=str(target)):
                r = run("overlay", "--config", DEMO, "--work", target, "--font-dir", "/nonexistent")
                self.assertNotEqual(r.returncode, 0)
                self.assertIn("输出目录必须在仓库之外", r.stderr)
        self.assertFalse((repo / "review-work-probe").exists())

    def test_output_symlink_into_repo_is_rejected(self):
        repo = HERE.parents[1]
        with tempfile.TemporaryDirectory() as d:
            link = Path(d) / "link-to-repo"
            link.symlink_to(repo, target_is_directory=True)
            r = run("overlay", "--config", DEMO, "--work", link / "review-work-probe", "--font-dir", "/nonexistent")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("输出目录必须在仓库之外", r.stderr)
        self.assertFalse((repo / "review-work-probe").exists())

    def test_external_command_failure_has_short_error(self):
        with tempfile.TemporaryDirectory() as d:
            fonts = Path(d) / "fonts"
            fonts.mkdir()
            for name in ("MiSans-Heavy.ttf", "Geist-VariableFont_wght.ttf"):
                (fonts / name).write_bytes(b"")
            r = run("overlay", "--config", DEMO, "--work", Path(d) / "work",
                    "--font-dir", fonts, "--chrome", "/nonexistent/chrome")
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("外部命令", r.stderr)

    def test_missing_render_dependency_has_short_error(self):
        import importlib.util
        if importlib.util.find_spec("numpy") is not None and importlib.util.find_spec("PIL") is not None:
            self.skipTest("render dependencies installed")
        with tempfile.TemporaryDirectory() as d:
            r = run("render", "--config", DEMO, "--work", Path(d) / "work",
                    "--media-root", d, "--font-dir", d)
        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("Traceback", r.stderr)
        self.assertIn("缺少 Python 依赖", r.stderr)

    def test_missing_faster_whisper_has_short_error(self):
        import importlib.util
        if any(importlib.util.find_spec(name) is None for name in ("numpy", "PIL")):
            self.skipTest("QA dependencies missing")
        if importlib.util.find_spec("faster_whisper") is not None:
            self.skipTest("faster-whisper installed")
        sys.path.insert(0, str(HERE))
        from qa import transcribe
        with self.assertRaises(ValueError) as caught:
            transcribe(Path("/nonexistent/video.mp4"), "small")
        self.assertIn("requirements-asr.txt", str(caught.exception))
        self.assertIn("--skip-asr", str(caught.exception))

class PythonVersionTests(unittest.TestCase):
    def test_python_older_than_minimum_is_rejected(self):
        import shutil
        old = shutil.which("python3.9")
        if old is None:
            self.skipTest("python3.9 not installed")
        r = subprocess.run([old, str(HERE / "run.py"), "validate", "--config", str(DEMO)],
                           capture_output=True, text=True, cwd=HERE)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("Python 3.10", r.stderr)
        self.assertNotIn("Traceback", r.stderr)



class SrtTests(unittest.TestCase):
    def test_srt_time_format(self):
        try:
            from render import srt_time
        except ImportError as exc:
            self.skipTest("render dependencies missing: %s" % exc.name)
        self.assertEqual(srt_time(0), "00:00:00,000")
        self.assertEqual(srt_time(2.5956521739130434), "00:00:02,596")
        self.assertEqual(srt_time(3661.5), "01:01:01,500")


if __name__ == "__main__":
    unittest.main()
