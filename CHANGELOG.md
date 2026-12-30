# Changelog

All notable changes are recorded here following [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added

- Add a standalone talking-head overlay pipeline in `pipelines/koubo-overlay/`. It renders vertical videos with subtitles and on-screen text locally using HTML/CSS, headless Chromium and FFmpeg, without DaVinci Resolve. It validates a per-video JSON config, checks on-screen text against the confirmed script, and runs output quality checks. It requires Python 3.10 or later and does not change the root CLI or the Resolve skills.
- Add `docs/pitfalls.md` and link it from the task index, workflow and product-vo guide, covering vertical-crop QA, SKU exclusion, effective speech-rate checks, typography hierarchy, Text+ outline vs shadow parameters, non-destructive brightening and Resolve scripting constraints.
- Document typography hierarchy, shadow-only emphasis and when to omit duplicate on-screen subtitles in the product-vo guide (refs #3, #4, #7).
- Extend the pitfalls guide and pre-delivery checklist with voice-led picture cutting, stable caption slots inside a continuous shot, cumulative caption persistence, and Fusion Text+ whole-layer reveal so outline and shadow do not ghost when a line is hidden.
- Add a script-to-screen fact check to the pitfalls guide and checklist: confirm every offer tier, multiplier, quantity, deadline and benefit has an on-screen landing instead of surviving only in the script notes.

### Fixed

- Guard overlay renders against overwrites, align talking shots at audio splices, verify price roles and cross-segment terms, and reject stale render evidence and mismatched audio durations.

## [0.1.1] - 2026-12-29

First tagged snapshot after the untagged 0.1.0 development baseline. The Resolve assembly path has offline tests. Live writes and multi-cut production remain experimental.

### Fixed

- Keep layout and caption preferences scoped to the relevant brief and revision during selection, editing, review and export. Exclude private preference files from public commits.

### Added

- Require topic branches and pull requests for main. Add a local branch guard to `sh checks.sh --commit` and tag the verified merge.
- Document cross-device handoffs, routine documentation review and release checks. Verify that VERSION matches the latest dated changelog entry.
- Four Agent Skills for script-driven Resolve editing, footage selection, read-only review and local delivery.
- Generate a guarded Resolve MCP assembly script for one revision with separate audio stems or sync sound. Exercise assembly and failure recovery offline.
- Inspect the current or a named timeline without changing the active timeline. Report track states, timing and optional source details.
- Documented reserved rights, maintainer attribution and the public licensing inquiry channel.
- Check a single edit plan and draft Mandarin readings for supported quantities and units.
- Select versioned editing profiles and trace private revisions with optional SHA-256 verification.
- Follow bilingual setup instructions, task-specific handoff guidance and a contributor guide.
- Check local documentation links, profile guides, private data exposure and invalid revision chains in the test workflow.

### Changed

- Product checks now require `--reviews` and `--media-root`. Use source paths relative to that root. Missing approvals, changed footage and overlaps with rejected source ranges block the check.
- Run `check PROFILE PLAN` in place of the previous single-argument command. Schema 2 requires a profile and audio mode. Preserve historical manifests and migrate copies only.
- Apply product, offer, voice and pacing requirements according to the selected profile.

[Unreleased]: https://github.com/czh-org/reel-edit/compare/v0.1.1...HEAD
[0.1.1]: https://github.com/czh-org/reel-edit/tree/v0.1.1
