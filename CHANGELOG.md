# Changelog

All notable changes are recorded here following [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Fixed

- Keep layout and caption preferences scoped to the relevant brief and revision during selection, editing, review and export. Exclude private preference files from public commits.
- Document cross-device handoffs using independent Git checkouts and private project indexes.

### Added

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

[Unreleased]: https://github.com/czh-org/reel-edit/commits/main/
