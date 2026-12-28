# Release criteria

Use MAJOR.MINOR.PATCH. During 0.x, advance minor for a capability or breaking schema change and patch for compatible fixes. Ship only after the corresponding evidence passes. Keep pending changes in Unreleased. On release move them under a dated version heading, add comparison links, and tag vX.Y.Z after authorization. Use English for commits, changelog and release notes. Cut revisions v01, v02 and manifest schema numbers evolve independently.

| Target | Exit evidence |
| --- | --- |
| 0.1.0 | Single-cut manifest gate, failure tests, manual render review |
| 0.2.0 | SKU-specific approved ranges, rejection examples, review of motion and legibility |
| 0.3.0 | Human-verified readback of quantities and units, measured audio and actual timeline comparison |
| 0.4.0 | Dry-run one script into five distinct plans, deterministic reruns and collision recovery |
| 0.5.0 Beta | Three consecutive supervised five-cut runs across at least two SKUs. Five separate editable timelines per script. Zero wrong SKUs, spoken display-only terms, price errors, offline frames, rejected shots or overwrites. Approve all exports and demonstrate recovery of one failed cut without touching siblings. |
| 1.0.0 | Stable schema, migration fixtures, documented recovery and independent operator sign-off |
