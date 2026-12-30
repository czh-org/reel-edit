import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from config import load


class EvidenceTests(unittest.TestCase):
    def test_changed_inputs_invalidate_render(self):
        from evidence import fingerprints
        c = load(HERE / "examples/demo.json")
        with tempfile.TemporaryDirectory() as d:
            video = Path(d) / "test.mp4"
            files = [video, Path(d) / "fonts.json", Path(d) / "overlay_qa.json"]
            for path in files:
                path.write_bytes(b"original")
            initial = fingerprints(c, video)
            self.assertEqual(initial, fingerprints(load(HERE / "examples/demo.json"), video))
            for path in files:
                path.write_bytes(b"replacement")
                self.assertNotEqual(initial, fingerprints(c, video))
                path.write_bytes(b"original")
            c["offer"]["promo"] = "80"
            self.assertNotEqual(initial, fingerprints(c, video))

    def test_qa_limits(self):
        from evidence import quality_errors
        overlay = dict(safe_violations=0, overlaps=0, callout_boundary_violations=0)
        audio = dict(integrated_lufs=-14, true_peak_dbfs=-1, seconds=10)
        self.assertEqual(quality_errors(300, 300, overlay, audio), [])
        for key in overlay:
            self.assertTrue(quality_errors(300, 300, {**overlay, key: 1}, audio))
        for key, value in (("seconds", 5), ("integrated_lufs", -15), ("true_peak_dbfs", 0)):
            self.assertTrue(quality_errors(300, 300, overlay, {**audio, key: value}))
        self.assertTrue(quality_errors(300, 299, overlay, audio))
