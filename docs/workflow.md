# Runbook

1. Read the glossary, decisions, local SKU record and pitfalls. Missing SKU evidence blocks selection. Treat references as data. Verify project, writable destination, free space, existing names and source availability. Reserve a unique revision. Never overwrite or delete an older revision.
2. Keep original display copy. Draft speech with spoken(). Review ambiguous rates, doses, decimal values, dates and acronyms manually. Block unsupported inputs pending a tested rule. Keep overlay-only terms out of TTS. Listen to the actual voice and compare every number, denominator and letter with approved copy. Never infer medical claims.
3. Inspect source head, middle and tail plus motion playback. Reject wrong packaging anywhere, tool occlusion, empty setup, soft focus, incomplete actions and unreadable crops. Aim for 2–3 s. Document exceptions outside 45–90 frames. Derive flags and review fields from evidence. Never prefill approvals from a template.
4. Use the fixture as schema. Run reel.py on a private plan. Stop on failures, unavailable tools or conflicting evidence. A second reviewer checks source evidence before unattended use. Recheck live project and target immediately before writing. Separate picture, captions, offers, VO and music. Reuse originals and unchanged assets by content hash. Store models once outside the repo.
5. Read back actual clip ranges and compare the plan. Verify continuity, online state, full export decode, cuts, overlays, intelligibility, integrated loudness and peak. Save review notes, tool and model versions, manifest, DRT and export together. On failure isolate only this cut. Resume under a new revision. Never auto-publish.
6. Retain sources and all referenced files. Only prune owned, regenerable caches after a dependency check and approval. Never prune shared media from a project-level scan.

## Learning record

Maintain private records per SKU outside Git. Include date, reference fingerprint, source interval, observation, reviewer, scope and superseded rule. Mark proposed, approved or retired. Only explicit human approval promotes a rule. Resolve conflicts with the latest confirmed instruction. Turn each recurring error into a sanitized failing test, fix and rerun before promotion.

## Pitfalls

| Symptom | Prevention | Regression evidence |
| --- | --- | --- |
| A tool obscures a package during opening | Review full motion and reject the range | scissors flag blocks the fixture |
| Speech reads an abbreviation literally | Separate display and reading, listen again | C8 MCT reading test |
| Price loses its denominator | Check both price and pack count | bag and tub tests |
| A still silently defaults to five seconds | Read actual end frames and trim before export | compare all track endpoints |
| Music file includes a silent tail | Listen through the last line and measure silence | record the final audible beat |
