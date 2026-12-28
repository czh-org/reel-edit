import json
import subprocess
import sys
import unittest
from pathlib import Path


def cli(*args):
    return subprocess.run([sys.executable, str(Path(__file__).resolve().parents[1] / 'reel.py'), *args],
                          text=True, capture_output=True)


class Routes(unittest.TestCase):
    def test_exact_profile_only(self):
        for key in ('in-feed/product-vo@1', 'in-feed/presenter@1', 'editorial/interview@1'):
            result = cli('route', key)
            self.assertEqual(result.returncode, 0, result.stderr)
            route = json.loads(result.stdout)
            self.assertEqual(route['profile'], key)
            self.assertTrue(Path(route['guide']).is_file())
        for key in ('in-feed', 'in-feed/interview@1', 'in-feed/product-vo@2', '../notes'):
            self.assertNotEqual(cli('route', key).returncode, 0)

    def test_ambiguous_inputs_never_get_a_pass(self):
        import tempfile
        from test_gate import fixture
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'plan.json'
            profile = 'in-feed/product-vo@1'
            raw = json.dumps(fixture())
            path.write_text(raw)
            result = cli('check', profile, path)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)['scope'], 'manifest only')
            for unsafe in ['{"profile":"editorial/interview@1",' + raw[1:],
                           raw.replace('"schema": 2', '"schema": 1'),
                           raw.replace('"start": 0', '"zoom": NaN, "start": 0', 1),
                           raw.replace('cut_v02', '未编号_v02'),
                           raw.replace('cut_v02', 'CUT_v01'),
                           raw.replace('cut_v02', 'cut_v00')]:
                path.write_text(unsafe)
                self.assertNotEqual(cli('check', profile, path).returncode, 0)
