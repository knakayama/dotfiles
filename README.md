# My Dotfiles

Use `uv run install.py link --dry-run` to preview what this checkout will
change in your home directory. The Python installer replaces `main.go`.

## Preview and install

Install Git and [mise](https://mise.jdx.dev/getting-started.html) on macOS
or Linux. From the checkout, review the [tool versions](.config/mise/config.toml)
before trusting the configuration. With mise activated in your shell, run

```sh
mise trust
mise install uv
uv sync --locked
uv run install.py status
uv run install.py link --dry-run
```

Check any `migrate`, `blocked` or `conflict` entries before running
`uv run install.py link`.

- **Migrate** replaces whole-directory links to this checkout's `.agents` or
  `.agents/skills` with individual links.
- **Blocked** means a parent path prevents safe access. **Conflict** means
  something else occupies the destination. The installer preserves both and
  may process other paths. Resolve conflicts and rerun the command.

The installer links only `~/.config/mise/config.toml`. If you already have
a personal file there, the installer reports a conflict and preserves it.
Review both files before choosing your global defaults. Other mise files
stay in place. Run `mise ls --current` to check which versions take effect.
The supplied Zsh configuration activates mise in new shells.

Each skill directory with a `SKILL.md` gets its own link. To install only
the review skill or download its references, follow the
[architecture review guide](.agents/skills/architecture-review/README.md).

## Update submodules or remove links

Run `uv run install.py submodule` to initialize and update Git submodules
recursively. Git may contact the network.

Preview cleanup with `uv run install.py clean --dry-run`, then run
`uv run install.py clean`. Cleanup removes links to this checkout,
including old rtx and IPython links. It preserves personal profiles and history.
The installer copies a missing Karabiner configuration once and leaves it
in place on cleanup. Dry runs leave managed paths unchanged, though uv may
populate its cache and project environment.

## Check a change

Python 3.15 is the minimum supported version. The checkout pins 3.15.3 for
development. Run the full checks from the root.

```sh
uv run ruff format --check .
uv run ruff check .
uv run ty check
uv run pytest
```

Use `uv run ruff format .` to apply formatting. For a focused test run,
pass `tests/` or `.agents/skills/architecture-review/tests/` to `uv run pytest`.
See the [Python design](docs/python-design.md) for how the installer manages
links and how skills run independently of the project under review.

## CI and dependency updates

[CI](.github/workflows/ci.yaml) runs on pull requests, pushes to `main` and
manual dispatch. It checks the Actions lock, workflow syntax, YAML files,
the review launcher and the Python checks above. Use `.yaml` for YAML files.
When changing an action version, run
[`gh actions-lock`](https://github.com/github/gh-actions-lock) and commit
the updated `.github/workflows/actions.lock` with the workflow.

[Dependabot](.github/dependabot.yaml) checks uv and GitHub Actions monthly.
Each ecosystem has one open version-update PR at a time. Security updates
are grouped separately. The version cooldowns apply to routine updates.
