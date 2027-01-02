# Working on these dotfiles

Keep this personal macOS and Linux setup easy to maintain. Limit changes to
the request and prefer existing tool features over new dependencies or custom code.

## Protect the home directory and private data

- Use fictional fixtures and point HOME and XDG paths at temporary directories.
  Never apply or remove dotfiles in the user's home during tests. mise follows
  parent symlinks and can include global declarations.
- This repository is public. Keep credentials, internal URLs, private profiles,
  organization policies, downloaded references and real review reports outside
  the checkout. Use XDG locations for local configuration and data.

## Let mise manage installation

- Declare dotfiles and individual skill directories in the root `mise.toml`.
  Use native `mise dot` commands in installation instructions. Avoid custom
  installers and manual link creation.
- Keep global tool versions in `.config/mise/config.toml` and project tasks
  in the root `mise.toml`. Prefer shared mise tasks for local and CI checks.
- When retiring a feature, remove its obsolete settings, dependencies, tests
  and documentation. Leave previously installed files alone. Do not add
  migration or cleanup code for paths this repository no longer manages.

## Keep skills self-contained

- Use [skill-design](.agents/skills/skill-design/SKILL.md) when proposing,
  reviewing or changing skills. Name principles `principle-<topic>` and
  workflows after their task.
- Keep the routing table in `.agents/skills/engineering-mode/SKILL.md` and
  individual mise entries in sync with additions, renames and removals.
  Keep optional external skills out of mise.
- Follow the [Agent Skills specification](https://agentskills.io/specification).
  Write instructions and documentation in English. Keep `SKILL.md` concise
  and load detailed references only when needed.
- Keep scripts, assets, references and tests inside each skill. Isolate skill
  execution from the target project's environment and dependencies.
- Use `principle-core-message-writing` for documentation. Describe the supported
  workflow and remove stale alternatives when it changes.

## Verify repository behavior

- Use uv and the Python versions declared in `pyproject.toml` and `.python-version`.
  Keep runtime dependencies minimal and commit `uv.lock` with dependency changes.
- Test behavior this repository implements. Avoid duplicating third-party
  tools' tests. Run `mise run check` for Python and skill changes. Fix failures
  without weakening Ruff, ty or pytest settings.
- For skill registration changes, preview and apply twice in an isolated
  home. Check installed targets and preserve unrelated skill directories.
- If the same approach fails twice, recheck assumptions before trying again.

## Submit changes

- Use Conventional Commits. Write commit messages, PR titles and descriptions
  in English. Report checks and any remaining verification gaps.
- Push review fixes to the existing PR branch. Check CI after pushing.
  Merge only when the user explicitly requests it.
