import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from test_gate import fixture
from test_routes import cli


class ProductReview(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan = fixture()
        self.media = self.root / 'take'
        self.media.write_bytes(b'synthetic source')
        self.row = dict(sha256=hashlib.sha256(self.media.read_bytes()).hexdigest(),
                        source_frames=90, source_fps=30, in_frame=0, out_frame=90,
                        decision='approved', reviewer='editor', reason='complete action')
        self.reviews = dict(schema=1, project='demo', sku='A', ranges=[self.row])

    def run_check(self, *args):
        path = self.root / 'plan.json'
        path.write_text(json.dumps(self.plan))
        (self.root / 'reviews.json').write_text(json.dumps(self.reviews))
        return cli('check', self.plan['profile'], path, *args)

    def reviewed(self):
        return self.run_check('--reviews', self.root / 'reviews.json', '--media-root', self.root)

    def test_rejection_overrides_approval_even_if_shot_has_no_flags(self):
        rejected = dict(self.row, decision='rejected', reason='obstruction')
        self.reviews['ranges'].append(rejected)
        for a, b in [(15, 75), (0, 16), (74, 90), (40, 41), (0, 90), (0, 15), (75, 90)]:
            rejected.update(in_frame=a, out_frame=b)
            with self.subTest(a=a, b=b):
                result = self.reviewed()
                if b == 15 or a == 75:
                    self.assertEqual(result.returncode, 0, result.stderr)
                else:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('rejected range', result.stderr)

    def test_missing_or_mismatched_evidence_blocks_product_check(self):
        self.assertNotEqual(self.run_check().returncode, 0)
        self.assertNotEqual(self.run_check('--media-root', self.root).returncode, 0)
        for record, changes in [(self.reviews, dict(schema=True, project='other', sku='B')),
                                (self.row, dict(in_frame=16, out_frame=74, source_frames=95,
                                                source_fps=25, reviewer=' ', reason='',
                                                decision='review', sha256='invalid'))]:
            for key, value in changes.items():
                old = record[key]
                with self.subTest(key=key):
                    record[key] = value
                    self.assertNotEqual(self.reviewed().returncode, 0)
                record[key] = old

    def test_fingerprint_survives_rename_but_detects_replacement(self):
        self.media.rename(self.root / 'renamed')
        self.plan['shots'][0]['source'] = 'renamed'
        self.assertEqual(self.reviewed().returncode, 0)
        (self.root / 'renamed').write_bytes(b'new footage')
        self.assertNotEqual(self.reviewed().returncode, 0)

    def test_bad_rejection_cannot_silently_disappear(self):
        for change in [dict(in_frame=-1), dict(out_frame=91), dict(in_frame=True),
                       dict(in_frame=50, out_frame=20), dict(decision='reject'),
                       dict(sha256='oops'), dict(source_fps=25)]:
            self.reviews['ranges'] = [self.row, dict(self.row, decision='rejected') | change]
            with self.subTest(change=change):
                self.assertNotEqual(self.reviewed().returncode, 0)

    def test_direct_product_check_cannot_skip_reviews(self):
        from reel import check
        with self.assertRaisesRegex(ValueError, "requires"):
            check(self.plan, self.plan["profile"])

    def test_outside_media_root_is_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            outside = Path(tmp) / "take"
            outside.write_bytes(self.media.read_bytes())
            (self.root / "external").symlink_to(outside)
            self.plan["shots"][0]["source"] = "external"
            self.assertNotEqual(self.reviewed().returncode, 0)
