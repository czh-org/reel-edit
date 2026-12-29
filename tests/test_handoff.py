"""Check the paths a reader without chat history must follow."""
import re
import unittest
from pathlib import Path

from styles import STYLES

ROOT = Path(__file__).resolve().parents[1]


class Handoff(unittest.TestCase):
    def test_entry_points_and_local_links(self):
        required = {
            "README.md": {"AGENTS.md", "docs/index.md", "docs/workflow.md"},
            "README.en.md": {"AGENTS.md", "docs/index.md", "docs/workflow.md"},
            "AGENTS.md": {"docs/index.md", "docs/workflow.md", "docs/agents/handoff.md"},
        }
        for path in [*ROOT.glob("*.md"), *(ROOT / "docs").rglob("*.md"), *(ROOT / "skills").rglob("*.md")]:
            name = path.relative_to(ROOT).as_posix()
            with self.subTest(page=name):
                links = set(re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")))
                self.assertFalse(required.get(name, set()) - links)
                for link in links:
                    if link.startswith(("https://", "http://", "#")):
                        continue
                    target = (path.parent / link.split("#")[0]).resolve()
                    self.assertTrue(target.is_relative_to(ROOT) and target.is_file(), link)
        for name in required:
            self.assertTrue((ROOT / name).is_file(), name)

    def test_index_matches_registered_guides(self):
        index = ROOT / "docs/index.md"
        entries = re.findall(r"\[([^\]]+@\d+)\]\(([^)]+)\)", index.read_text(encoding="utf-8"))
        self.assertCountEqual([(key, (index.parent / guide).resolve()) for key, guide in entries],
                              [(s.profile, ROOT / s.guide) for s in STYLES])

    def test_shared_skill_entry_points(self):
        skills = ROOT / "skills"
        for directory in skills.glob("*/SKILL.md"):
            name = directory.parent.name
            body = directory.read_text(encoding="utf-8")
            self.assertRegex(body, rf'^---\nname: {re.escape(name)}\ndescription: .+\n---\n')
            self.assertNotIn("[TODO", body)
            for entry in ("README.md", "README.en.md", "AGENTS.md"):
                self.assertIn(f"(skills/{name}/SKILL.md)", (ROOT / entry).read_text())
            self.assertIn("$" + name, (directory.parent / "agents/openai.yaml").read_text())
        for name in ("reel-edit", "reel-select", "reel-review", "reel-deliver"):
            self.assertTrue((skills / name / "SKILL.md").is_file())

    def test_preference_routing_and_privacy(self):
        import subprocess
        for skill in (ROOT / "skills").glob("*/SKILL.md"):
            body = skill.read_text(encoding="utf-8")
            self.assertIn("PREFERENCES.md", body)
            self.assertIn("(../../docs/editing-preferences.md)", body)
        for path, ignored in (("docs/editing-preferences.md", False), ("PREFERENCES.md", True),
                              ("example/Preferences.md", True)):
            result = subprocess.run(["git", "check-ignore", "--no-index", "-q", path], cwd=ROOT)
            self.assertEqual(result.returncode, 0 if ignored else 1, path)

    def test_development_entry_point_and_release_notes(self):
        from datetime import date
        for name in ("AGENTS.md", "CONTRIBUTING.md", "ROADMAP.md"):
            self.assertIn("(docs/agents/development.md)", (ROOT / name).read_text())
        version = (ROOT / "VERSION").read_text().strip()
        notes = (ROOT / "CHANGELOG.md").read_text()
        headings = re.findall(r"^## (.+)$", notes, re.MULTILINE)
        self.assertEqual(headings[0], "[Unreleased]")
        versions = []
        for heading in headings[1:]:
            match = re.fullmatch(r"\[(\d+\.\d+\.\d+)\] - (\d{4}-\d\d-\d\d)", heading)
            self.assertIsNotNone(match, heading)
            date.fromisoformat(match[2])
            versions.append(match[1])
            self.assertIn(f"[{match[1]}]: https://github.com/czh-org/reel-edit/", notes)
        self.assertEqual(versions[0], version)
        self.assertEqual(versions, sorted(set(versions), key=lambda v: tuple(map(int, v.split("."))), reverse=True))
        self.assertIn(f"[Unreleased]: https://github.com/czh-org/reel-edit/compare/v{version}...HEAD", notes)

    def test_commit_guard_rejects_main_before_checks(self):
        import subprocess
        import tempfile
        with tempfile.TemporaryDirectory() as work:
            subprocess.run(["git", "init", "-q", "-b", "main"], cwd=work, check=True)
            result = subprocess.run(["sh", ROOT / "checks.sh", "--commit"], cwd=work,
                                    capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertIn("topic branch", result.stderr)
