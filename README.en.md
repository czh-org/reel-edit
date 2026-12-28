# Reel Edit

[简体中文](README.md) · English

Reel Edit is a local command-line tool for DaVinci Resolve teams. Editors can check a shot plan before editing and trace the timelines, exports and media used for each revision during a handoff.

A product video might have several opening sequences, each revised multiple times. Reel Edit distinguishes creative variants from revisions, checks that timeline files match their exports and can verify file integrity with SHA-256.

## Features and scope

- **Select an editing profile.** Choose checks by [format and style](docs/index.md). The project includes a product voiceover workflow and example profiles for presenter demonstrations and interviews.
- **Validate a manifest.** Check timeline names, shot ranges, captions, audio durations and applicable product information.
- **Trace revisions.** Find records by variant, revision or profile and check parent revisions and file references.

The CLI reads local files only. Editing and rendering take place in Resolve. Editors review shot quality, speech accuracy and the final cut.

## Rights and licensing

**All rights reserved.** This repository is public for inspection. No additional license for use or commercialization is granted. See the [rights notice](NOTICE.md).

Maintained by [Eric (@whereseric)](https://github.com/whereseric) · [Licensing and partnership inquiries](https://github.com/czh-org/reel-edit/issues/new?title=Licensing%20inquiry) (public channel, omit sensitive information)

## Quick start

The following instructions are for authorized users.

Use Python 3.9 or later. The CLI requires only the standard library. Run these commands from the repository root to list profiles and inspect one set of rules.

```sh
python3 reel.py list
python3 reel.py route in-feed/product-vo@1
```

### Check a private project

Set `PROJECT` to a project directory outside the repository. This example checks a product promotion manifest and verifies the files indexed for ep1. Skip the history query for a new project.

Product plans require separate [review records](docs/reviews.md) and a trusted footage directory. Set `MEDIA_ROOT` to that directory and prepare `reviews.json`. Hashing selected footage reads the original files and may trigger cloud downloads.

```sh
python3 reel.py check in-feed/product-vo@1 "$PROJECT/plan.json" \
  --reviews "$PROJECT/reviews.json" --media-root "$MEDIA_ROOT"
python3 reel.py history "$PROJECT/reel-index.json" --variant ep1 --verify
```

Commands return a nonzero exit code on failure. Resolve any errors before modifying a project. See the [workflow](docs/workflow.md) for manifest fields, migration and archiving.

## Collaboration and support

- **Editors and reviewers** can find the current cut, review status and handoff notes in `00-剪辑索引.md` at the private project root.
- **AI assistants** should start with [AGENTS.md](AGENTS.md) and follow the [handoff guide](docs/agents/handoff.md).
- **Developers** can consult the [contribution guide](CONTRIBUTING.md) and report problems with sanitized examples in [GitHub Issues](https://github.com/czh-org/reel-edit/issues).

[Glossary](GLOSSARY.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md)
