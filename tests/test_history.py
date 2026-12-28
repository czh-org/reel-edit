import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from test_routes import cli


class History(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.index = self.root / "reel-index.json"
        self.records = []
        for version, parent in [('v01', None), ('v02', 'v01')]:
            files = {}
            for role, suffix in [('video', '.mp4'), ('timeline', '.drt')]:
                name = 'ep1_sample_' + version + suffix
                (self.root / name).write_bytes(name.encode())
                files[role] = dict(path=name, sha256=hashlib.sha256(name.encode()).hexdigest())
            self.records.append(dict(variant='ep1', revision=version, parent=parent, files=files,
                                     profile='in-feed/product-vo@1', status='review', summary='edit',
                                     timeline='ep1_sample_' + version))

    def run_index(self, *args):
        data = dict(schema=1, project='demo', records=self.records)
        self.index.write_text(json.dumps(data))
        return cli('history', self.index, *args)

    def test_trace_one_cut_and_detect_wrong_or_missing_media(self):
        result = self.run_index('--variant', 'ep1', '--revision', 'v02', '--verify')
        self.assertEqual(result.returncode, 0, result.stderr)
        rows = json.loads(result.stdout)['records']
        self.assertEqual([(row['revision'], row['parent']) for row in rows], [('v02', 'v01')])
        self.assertNotEqual(self.run_index('--variant', 'unknown').returncode, 0)
        second = self.records[1]
        second['parent'] = 'v02'
        self.assertNotEqual(self.run_index().returncode, 0)
        second['parent'] = 'v01'
        self.records.append(second.copy())
        self.assertNotEqual(self.run_index().returncode, 0)
        self.records.pop()
        second['files']['video']['path'] = 'ep1_sample_v01.mp4'
        self.assertNotEqual(self.run_index().returncode, 0)
        second['files']['video']['path'] = 'ep1_sample_v02.mp4'
        (self.root / 'ep1_sample_v02.mp4').write_bytes(b'changed')
        self.assertNotEqual(self.run_index('--verify').returncode, 0)
        (self.root / 'ep1_sample_v02.mp4').unlink()
        self.assertNotEqual(self.run_index().returncode, 0)

    def test_same_revision_from_another_variant_is_blocked(self):
        record = self.records[0]
        for role in ('timeline', 'video'):
            link = record['files'][role]
            old = link['path']
            new = old.replace('ep1_', 'ep2_')
            (self.root / new).write_bytes((self.root / old).read_bytes())
            link['path'] = new
            if role == 'video':
                record['timeline'] = Path(new).stem
            with self.subTest(role=role):
                self.assertNotEqual(self.run_index('--verify').returncode, 0)
            link['path'] = old

    def test_reject_external_links_and_incompatible_style(self):
        self.records[1]['profile'] = 'editorial/interview@1'
        self.assertNotEqual(self.run_index().returncode, 0)
        self.records[1]['profile'] = self.records[0]['profile']
        self.records[1]['files']['script'] = dict(path='../private', sha256='0'*64)
        self.assertNotEqual(self.run_index().returncode, 0)
        with tempfile.TemporaryDirectory() as external:
            source = Path(external) / 'private'
            source.write_bytes(b'test')
            (self.root / 'link').symlink_to(source)
            self.records[1]['files']['script']['path'] = 'link'
            self.assertNotEqual(self.run_index().returncode, 0)
