# Reel Edit

[简体中文](README.md) · English

Reel Edit is an agent-assisted editing workflow for DaVinci Resolve. Give an agent a script, footage location and delivery requirements. The agent selects shots, plans sound and captions, builds an editable timeline through Resolve MCP, reviews the cut and exports on request.

> Cut a vertical product promotion using this script and footage folder. Keep the previous cut intact. Show the offer dates on screen only. Deliver an editable timeline and a review file.

## Start with a task

[Set up the shared skills and Resolve connection](docs/skills.md), then describe the task or select an entry point. The full edit includes the relevant steps below.

| Task | Skill | Output |
| --- | --- | --- |
| Create or revise a cut | [reel-edit](skills/reel-edit/SKILL.md) | New timeline revision and review notes |
| Select footage | [reel-select](skills/reel-select/SKILL.md) | Source intervals and rejection reasons |
| Inspect or compare cuts | [reel-review](skills/reel-review/SKILL.md) | Read-only track evidence, findings and gaps |
| Export a revision | [reel-deliver](skills/reel-deliver/SKILL.md) | Requested files, verification and handoff |

The main [editing profile](docs/index.md) covers product promotions with voiceover. Presenter demos and interviews are examples. The new assembly script has offline tests. Live writes and batch production still need validation. Each host needs its own Resolve MCP connection. Editors retain final sign-off.

## Standalone talking-head overlay pipeline

[pipelines/koubo-overlay](pipelines/koubo-overlay/README.md) is a separate local rendering pipeline. It uses HTML/CSS, headless Chromium and FFmpeg to turn real talking-head and product footage into vertical videos with subtitles and on-screen text. It does not use DaVinci Resolve, the commands above or the skills. It requires Python 3.10 or later. Its documentation is in Simplified Chinese.

## Rights and licensing

**All rights reserved.** This repository is public for inspection. No additional license for use or commercialization is granted. See the [rights notice](NOTICE.md).

Maintained by [Eric (@whereseric)](https://github.com/whereseric) · [Licensing and partnership inquiries](https://github.com/czh-org/reel-edit/issues/new?title=Licensing%20inquiry) (public channel, omit sensitive information)

## Local checks and history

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

Use an independent Git checkout per device and resume from a [private project index](docs/adr/0002-project-context.md). Scope [editing preferences](docs/editing-preferences.md) to the requester, profile and creative variant.

- **Editors and reviewers** can find the current cut, review status and handoff notes in `00-剪辑索引.md` at the private project root.
- **AI assistants** should start with [AGENTS.md](AGENTS.md) and follow the [handoff guide](docs/agents/handoff.md).
- **Developers** use a separate branch for each change and submit a pull request for maintainer review. Consult the [contribution guide](CONTRIBUTING.md) and report problems with sanitized examples in [GitHub Issues](https://github.com/czh-org/reel-edit/issues).

[Glossary](GLOSSARY.md) · [Roadmap](ROADMAP.md) · [Changelog](CHANGELOG.md)
