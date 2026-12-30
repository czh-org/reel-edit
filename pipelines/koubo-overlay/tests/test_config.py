from __future__ import annotations

import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from config import load, media_path


class ConfigTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((HERE / "examples" / "demo.json").read_text(encoding="utf-8"))

    def compile(self, data):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "config.json"
            p.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
            return load(p)

    def test_valid_demo_frame_ranges(self):
        c = self.compile(self.data)
        shots = c["shots"]
        self.assertEqual(shots[0]["first"], 0)
        self.assertEqual(shots[-1]["end"], c["timeline"].frames)
        for a, b in zip(shots, shots[1:]):
            self.assertEqual(a["end"], b["first"])
        for s in shots:
            self.assertLess(s["first"], s["end"])
        for call in c["callouts"]:
            shot = next(s for s in shots if s["id"] == call["shot"])
            self.assertLessEqual(shot["first"], call["first"])
            self.assertLess(call["first"], call["end"])
            self.assertLessEqual(call["end"], shot["end"])

    def test_crossfade_duration(self):
        d = self.data
        c = self.compile(d)
        total = sum(e - s for s, e in d["audio"]["segments"]) - .015 * (len(d["audio"]["segments"]) - 1)
        self.assertAlmostEqual(c["timeline"].duration, total / d.get("speed", 1.15))
        self.assertEqual(c["timeline"].frames, int(round(total / d.get("speed", 1.15) * 30)))

    def test_timeline_maps_source_to_output(self):
        tl = self.compile(self.data)["timeline"]
        self.assertEqual(tl.out(0), 0)
        self.assertAlmostEqual(tl.out(3), 3 / 1.15)
        self.assertAlmostEqual(tl.out(5), (3 - .015) / 1.15)
        self.assertAlmostEqual(tl.out(8), tl.duration)
        with self.assertRaises(ValueError):
            tl.out(4)

    def test_reject_padding_or_shift(self):
        for field in ("padding", "shift"):
            d = copy.deepcopy(self.data)
            d["shots"][0][field] = 100
            with self.assertRaises(ValueError):
                self.compile(d)

    def test_reject_zoom_below_one(self):
        d = copy.deepcopy(self.data)
        d["shots"][1]["zoom"] = 0.8
        with self.assertRaises(ValueError):
            self.compile(d)

    def test_reject_callout_outside_shot(self):
        d = copy.deepcopy(self.data)
        d["callouts"][0]["end"] = d["shots"][-1]["start"] + .1
        with self.assertRaises(ValueError):
            self.compile(d)

    def test_reject_media_escape(self):
        for name in ("../private.mp4", "/tmp/private.mp4", "clips/../../private.mp4"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                media_path(Path(tempfile.gettempdir()), name)

    def assert_rejected(self, data, fragment):
        with self.assertRaises(ValueError) as caught:
            self.compile(data)
        self.assertIn(fragment, str(caught.exception))

    def test_reject_script_rows_index_out_of_range(self):
        for field in ("subtitles", "callouts"):
            d = copy.deepcopy(self.data)
            d["checks"]["script_rows"][0][field] = [9]
            with self.subTest(field=field):
                self.assert_rejected(d, "超出范围")

    def test_reject_script_rows_non_integer_index(self):
        for bad in ("0", 1.5, True, -1):
            d = copy.deepcopy(self.data)
            d["checks"]["script_rows"][0]["subtitles"] = [bad]
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.compile(d)

    def test_reject_non_numeric_times(self):
        cases = [
            (lambda d: d["audio"].__setitem__("segments", [["0", 3], [5, 8]]), "audio.segments"),
            (lambda d: d["audio"].__setitem__("segments", [[0, None], [5, 8]]), "audio.segments"),
            (lambda d: d.__setitem__("speed", "fast"), "speed"),
            (lambda d: d["shots"][1].__setitem__("start", "5"), "start"),
            (lambda d: d["shots"][1].__setitem__("in", "0"), "in"),
            (lambda d: d["callouts"][0].__setitem__("end", "1"), "end"),
            (lambda d: d["subtitles"][0].__setitem__("start", "0"), "start"),
        ]
        for mutate, fragment in cases:
            d = copy.deepcopy(self.data)
            mutate(d)
            with self.subTest(fragment=fragment):
                self.assert_rejected(d, fragment)

    def test_accept_relative_media(self):
        root = Path(tempfile.gettempdir())
        self.assertEqual(media_path(root, "clips/a.mp4"), (root / "clips" / "a.mp4").resolve())


class SpliceTests(unittest.TestCase):
    def test_shot_at_removed_gap_starts_on_retained_picture(self):
        from config import Timeline
        t = Timeline([[0, 3], [5, 8]], 1.15)
        self.assertEqual(t.picture_ranges(3, t.frames), [(78, 156, 5)])
        self.assertEqual(t.picture_ranges(0, t.frames), [(0, 78, 0), (78, 156, 5)])
        self.assertEqual(t.picture_ranges(6.5, t.frames), [(117, 156, 6.5)])


if __name__ == "__main__":
    unittest.main()
