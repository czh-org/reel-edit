# Contributing to Reel Edit

Use [GitHub Issues](https://github.com/czh-org/reel-edit/issues) for bug reports and proposals. Describe the expected outcome, the smallest reproducible example, the observed result and the relevant software versions. Use synthetic data. Keep client details, credentials, production media, local paths and private project records out of public reports.

Read the [rights notice](NOTICE.md) before preparing changes. Discuss proposed code contributions and permission to modify or redistribute the project with the maintainer first.

Follow the [development and release procedure](docs/agents/development.md) for documentation review, staging, identity checks, publication and cross-device handoff.

## Branches and reviews

Use a separate branch for every change, including documentation and releases. External contributors should work in a fork and submit a pull request against main. The maintainer reviews and merges through GitHub. The branch must be current, the required `verify` check must pass and review conversations must be resolved. Direct pushes, force pushes and deletion of main are blocked.

## Local checks

Use Python 3.9 or later and Gitleaks 8.24 or later. Run these commands from the repository root.

```sh
python3 -m unittest discover -s tests
git diff --check
sh checks.sh --commit
```

Include an example that should pass and one that should fail for each changed rule. For profile changes, update the [profile index](docs/index.md), guide and registry together. Check both README files when changing the command line. Describe any manual Resolve checks separately from automated results.

## Changes and releases

- Write commit messages in English. For new commits, follow [Conventional Commits 1.0.0](https://www.conventionalcommits.org/en/v1.0.0/). For example, `docs: clarify how to resume an edit`. Flag incompatible interface changes and include migration instructions.
- Document user-visible changes in English under [Unreleased](CHANGELOG.md). Follow [Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/). Group related changes by their effect on users.
- Apply [Semantic Versioning 2.0.0](https://semver.org/spec/v2.0.0.html) to the tool. The public interface includes skill names, task boundaries, CLI commands, exit behavior and supported data formats. Follow the [release criteria](ROADMAP.md) for pre-1.0 changes. Release notes are in English.
- Keep production revisions, profile revisions and file schema numbers independent. Changing an edit from v01 to v02 does not require a software release.

For skill changes, run the [routing and recovery checks](docs/skills.md), update both README files and document capability limits. Keep host-specific display metadata optional.

## Documentation

Follow [GitHub’s README guidance](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes) for the bilingual overview. Keep task routing in [AGENTS.md](AGENTS.md) using the [AGENTS.md format](https://agents.md/). Link to the shared workflow for operational details.
