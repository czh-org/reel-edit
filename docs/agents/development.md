# Development and release procedure

Use this procedure for repository changes. For an edit or a private preference change, use the [production workflow](../workflow.md). A new cut does not require a software release.

## Start or resume

1. Confirm the trusted repository, branch, working tree, last published tag and local commits ahead of the remote. Recheck remote state before publishing. Preserve unrelated edits. Read [AGENTS.md](../../AGENTS.md), [Unreleased](../../CHANGELOG.md), the [roadmap](../../ROADMAP.md) and relevant decisions. Treat handoffs as dated evidence.
2. State the smallest observable outcome, what must remain unchanged and a failure case. Choose one reviewable change. Use synthetic fixtures. Keep client material and device configuration outside Git.
3. Before editing, create a dedicated branch from the verified current main, for example `git switch -c fix/short-description origin/main`. Use `feat/`, `fix/`, `docs/` or `release/` as appropriate. Resume a matching branch after checking its base and scope. Keep main clean. A contributor without write access uses a branch in a fork and submits a pull request.

## Complete each change

Update affected documentation in the same change. Search for the previous command, name, version, behavior and limitations. Follow incoming links. Fix stale instructions, examples and translations. Preserve historical changelog entries and superseded decisions, linking replacements where relevant.

| Change | Review before committing |
| --- | --- |
| CLI, field or schema | Both READMEs, workflow, help, migration example and success/failure fixtures |
| Skill or routing | AGENTS.md, affected SKILL.md, setup guide, both READMEs and discovery tests |
| Editorial behavior | Profile index, guide, reviews, preference scope and handoff evidence |
| Capability or limitation | README status in both languages, roadmap exit evidence and release notes |
| Contributor process | Contribution guide, this procedure, local checks and CI instructions |

For user-visible changes add an English entry under Unreleased immediately. Describe impact, compatibility and required action. Group by Added, Changed, Deprecated, Removed, Fixed or Security. Explain any intentionally unchanged related document in the handoff when the reason is unclear.

Run the smallest relevant tests first. Stage only intended files. Inspect the staged diff and run `git diff --cached --check`, `sh checks.sh --commit` and the configured identity check before committing. With the maintainer's identity guard use `git idcheck --identity-only`. Keep hooks active. Commit a coherent, verified change promptly in English. Inspect author, committer and trailers privately afterward. Check the remaining worktree. Never rewrite published history.

## Publish a patch or milestone

1. Apply the [version criteria](../../ROADMAP.md). Ship compatible fixes when ready without waiting for the next milestone. Keep the current value of VERSION between releases. Do not claim untested live capabilities.
2. Review the full range from the previous tag, including unpushed commits. Match changes to changelog entries. Set VERSION to X.Y.Z, move pending notes into a dated English section, keep an empty Unreleased heading and update comparison links. For the first tag link its tree. Recheck both README files and roadmap status.
3. Run the same staged checks and commit the release. On a clean tree verify the configured account, push URL, remote branch ancestry and tag availability. Run `git idcheck` without flags on the maintainer's machine. For connector writes independently confirm the connector identity. Stop on mismatch, credential prompts, divergence or leaks.
4. Obtain explicit chat approval for each push, PR and merge. State the repository, branch, tag and scope. Push only the topic branch. Open a PR to main with a summary, checks and remaining risks. Review the full diff against the current base and verify the exact head SHA. Re-run identity checks before publishing. Never force, bypass rules or push directly to main.
5. Only the maintainer merges through GitHub after the required GitHub Actions `verify` job passes against the current base and all review threads are resolved. No second reviewer is required for the sole maintainer. Review external PRs before merging. Stop on new commits or a changed base and reassess. Confirm the merged SHA on main. Update a clean local main by fast-forward only.
6. For an authorized release, confirm main CI passes, the intended version is present at the merged commit and the tag is unused. Create an annotated vX.Y.Z tag on that exact commit, then push only that tag with explicit approval. Verify the remote peeled tag matches the merge. A hosted Release, if requested, uses the same tag and English notes. Leave failed published versions intact and correct them with a subsequent patch.

## Leave a portable handoff

Update the private coding project index at a checkpoint or before changing devices. Record the date, version, commit, local versus published status, checks, limitations, next action and links to canonical docs. Use one dated note per checkpoint. Do not copy credentials, raw conversations, customer data or a working Git checkout into synced storage.
