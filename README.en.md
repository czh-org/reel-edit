# Reel Edit

[简体中文](README.md) · English

Read-only preflight for DaVinci Resolve. Select an editing style, trace revisions and check a private plan. The editor or agent handles editing, captions and timeline exports in Resolve.

Start with the [profile index](docs/index.md). The product voiceover promotion has a production case. The presenter and interview profiles are examples for testing rule isolation.

## Quick start

Run from the repository root with Python 3.9+ and the standard library.

```sh
python3 -m unittest discover -s tests
python3 reel.py list
python3 reel.py route in-feed/product-vo@1
```

Set PROJECT to a private project directory. This example assumes an indexed product promotion. Skip history for a new project.

```sh
python3 reel.py history "$PROJECT/reel-index.json" --variant ep1 --verify
python3 reel.py check in-feed/product-vo@1 "$PROJECT/plan.json"
```

Stop on failure. A pass still requires motion review, live project checks and export review. Migrate a copy of each legacy plan to schema 2 with explicit profile and audio mode. Recheck evidence and target names. Keep production data outside Git. Run `sh checks.sh` with Gitleaks 8.24+ before committing.

[Runbook](docs/workflow.md) · [Examples and tests](tests/test_gate.py) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md) · [Glossary](GLOSSARY.md)
