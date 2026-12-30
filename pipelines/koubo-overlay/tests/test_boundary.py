"""Check that the koubo overlay pipeline and the Resolve workflow stay separate."""
from __future__ import annotations

import ast
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ROOT = HERE.parents[1]
ROOT_MODULES = {"reel", "media", "styles", "history", "assemble", "prepare", "readback"}
PIPELINE_MODULES = {"config", "overlays", "render", "qa", "script_check", "run"}


def imported_names(path: Path) -> set:
    names = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            names.update(x.name.split(".")[0] for x in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            names.update(x.name.split(".")[0] for x in node.names)
    return names


def mentions_pipeline(path: Path) -> bool:
    text = path.read_text(encoding="utf-8")
    return "koubo-overlay" in text or "koubo_overlay" in text


class BoundaryTests(unittest.TestCase):
    def test_pipeline_does_not_import_resolve_modules(self):
        for p in sorted(HERE.rglob("*.py")):
            self.assertFalse(ROOT_MODULES & imported_names(p), p.relative_to(HERE))

    def test_root_and_skills_do_not_import_pipeline(self):
        files = list(ROOT.glob("*.py")) + list((ROOT / "skills").rglob("*.py")) + list((ROOT / "tests").glob("*.py"))
        for p in files:
            self.assertFalse(PIPELINE_MODULES & imported_names(p), p.relative_to(ROOT))
            self.assertFalse(mentions_pipeline(p), p.relative_to(ROOT))


if __name__ == "__main__":
    unittest.main()
