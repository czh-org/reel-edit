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

    def test_render_requires_media_root(self):
        with tempfile.TemporaryDirectory() as d:
            r = run("render", "--config", DEMO, "--work", Path(d) / "work", "--font-dir", d)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--media-root", r.stderr)

    def test_output_inside_template_is_rejected(self):
        r = run("overlay", "--config", DEMO, "--work", HERE / "work-test", "--font-dir", "/nonexistent")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("outside the template", r.stderr)
        self.assertFalse((HERE / "work-test").exists())

    def test_qa_requires_media_root(self):
        with tempfile.TemporaryDirectory() as d:
            r = run("qa", "--config", DEMO, "--work", Path(d) / "work")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--media-root", r.stderr)

    def test_qa_fails_when_video_is_missing(self):
        try:
            import numpy  # noqa: F401
            import PIL  # noqa: F401
        except ImportError as exc:
            self.skipTest("QA dependencies missing: %s" % exc.name)
        with tempfile.TemporaryDirectory() as d:
            r = run("qa", "--config", DEMO, "--work", Path(d) / "work", "--media-root", d, "--skip-asr")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("rendered video not found", r.stderr)

    def test_qa_output_inside_template_is_rejected(self):
        r = run("qa", "--config", DEMO, "--work", HERE / "work-test", "--media-root", "/tmp")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("outside the template", r.stderr)
        self.assertFalse((HERE / "work-test").exists())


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
