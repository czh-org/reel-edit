# Reel Edit

[简体中文](README.md) · English

Local preflight for vertical DaVinci Resolve edits. Version 0.1.0 checks a manifest and drafts Mandarin readings. An operator or agent uses Resolve MCP to make the edit. This CLI is read-only.

## Quick start

Run from the repository root with Python 3.9+ and the standard library.

```sh
python3 -m unittest discover -s tests
python3 reel.py /path/to/plan.json
```

See [fixture()](tests/test_gate.py) for the minimum schema. Intervals use inclusive starts and exclusive ends. Use 30 fps timeline frames and native source frames. Stop on nonzero exit. A pass verifies declared constraints only. Inspect actual media and the rendered cut.

## Workflow

1. Read the live project, timelines and SKU reference. Build a private manifest.
2. Separate captions, speech and display-only terms. Verify quantities, units and qualifiers.
3. Review action and framing, run preflight, then create a new cut using existing media.
4. Read tracks back, sample frames, listen and verify the export. Keep the manifest and DRT.

[Runbook](docs/workflow.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md) · [Glossary](GLOSSARY.md)

Keep production files outside Git. Run `sh checks.sh` with Gitleaks 8.24+ before committing. Publish only generic code, sanitized documents and synthetic tests.
