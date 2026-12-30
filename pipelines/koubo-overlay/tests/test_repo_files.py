"""Allow and deny cases for the koubo overlay pipeline file exceptions."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
PIPELINE = "pipelines/koubo-overlay/"


class PipelineFileChecks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name) / "repo"
        shutil.copytree(ROOT, self.repo, ignore=shutil.ignore_patterns(".git", "__pycache__", "node_modules", ".venv"))
        self.git("init", "-q", "-b", "topic")
        self.git("add", "-A")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, check=True, capture_output=True, text=True)

    def add(self, name, content="x\n"):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_text(content, encoding="utf-8")
        self.git("add", "-f", "--", name)

    def files_check(self):
        return subprocess.run(["sh", "checks.sh", "--files"], cwd=self.repo, capture_output=True, text=True)

    def ignored(self, name):
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_text("{}\n", encoding="utf-8")
        return subprocess.run(["git", "check-ignore", "-q", "--no-index", "--", name], cwd=self.repo).returncode == 0

    def test_baseline_passes(self):
        result = self.files_check()
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_pipeline_assets_are_allowed(self):
        for name in (PIPELINE + "style.css", PIPELINE + "render_overlays.js", PIPELINE + "examples/demo.json",
                     PIPELINE + "package.json", PIPELINE + "package-lock.json",
                     PIPELINE + "requirements.txt",
                     PIPELINE + "requirements-asr.txt"):
            with self.subTest(name=name):
                self.add(name, "{}\n")
                result = self.files_check()
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.git("rm", "-q", "-f", "--cached", "--", name)
                (self.repo / name).unlink()

    def test_same_types_outside_pipeline_are_rejected(self):
        for name in ("style.css", "docs/style.css", "tools/render.js", "examples/demo.json",
                     "package.json", "package-lock.json", "requirements.txt", "skills/reel-edit/style.css",
                     "pipelines/other/style.css"):
            with self.subTest(name=name):
                self.add(name, "{}\n")
                result = self.files_check()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Unapproved public file", result.stderr)
                self.git("rm", "-q", "-f", "--cached", "--", name)
                (self.repo / name).unlink()

    def test_media_fonts_and_other_json_inside_pipeline_are_rejected(self):
        for name in (PIPELINE + "out.mp4", PIPELINE + "frame.png", PIPELINE + "MiSans-Bold.ttf",
                     PIPELINE + "Geist-VariableFont_wght.ttf", PIPELINE + "demo.srt",
                     PIPELINE + "examples/tmall.json", PIPELINE + "campaign.json",
                     PIPELINE + "examples/demo.json.bak", PIPELINE + "requirements.in"):
            with self.subTest(name=name):
                self.add(name, b"\x00\x01" if name.endswith((".mp4", ".png", ".ttf")) else "{}\n")
                result = self.files_check()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Unapproved public file", result.stderr)
                self.git("rm", "-q", "-f", "--cached", "--", name)
                (self.repo / name).unlink()

    def test_private_location_inside_pipeline_is_rejected(self):
        self.add(PIPELINE + "notes.md", "source: /" + "Users/someone/clip\n")
        result = self.files_check()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Private location", result.stderr)

    def test_other_private_location_prefixes_are_rejected(self):
        for prefix in ("/" + "home/someone/", "/" + "workspace/project/", "/" + "cursor/stores/"):
            with self.subTest(prefix=prefix):
                self.add(PIPELINE + "notes.md", "source: " + prefix + "clip\n")
                result = self.files_check()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("Private location", result.stderr)
                self.git("rm", "-q", "-f", "--cached", "--", PIPELINE + "notes.md")
                (self.repo / (PIPELINE + "notes.md")).unlink()

    def test_gitignore_exceptions_are_limited_to_pipeline(self):
        for name in (PIPELINE + "examples/demo.json", PIPELINE + "package.json", PIPELINE + "package-lock.json"):
            self.assertFalse(self.ignored(name), name)
        for name in (PIPELINE + "examples/tmall.json", PIPELINE + "campaign.json", "demo.json",
                     "examples/demo.json", "package.json", "package-lock.json"):
            self.assertTrue(self.ignored(name), name)
        node = self.repo / PIPELINE / "node_modules" / "puppeteer-core"
        node.mkdir(parents=True, exist_ok=True)
        (node / "index.js").write_text("", encoding="utf-8")
        self.assertTrue(self.ignored(PIPELINE + "node_modules/puppeteer-core/index.js"))


if __name__ == "__main__":
    unittest.main()
