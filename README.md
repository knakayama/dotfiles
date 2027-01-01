# My Dotfiles

Use Git and [uv](https://docs.astral.sh/uv/getting-started/installation/) on macOS
or Linux. Python 3.15 is the minimum. This checkout pins CPython 3.15.3 for
development. Use a recent uv that can install that patch release.

## Install

Run from the checkout. Preview changes before linking into your home directory.

```sh
uv sync --locked
uv run install.py status
uv run install.py link --dry-run
uv run install.py link
```

Run `uv run install.py submodule` to initialize and update Git submodules
recursively. This can access the network. To remove managed links, preview
with `uv run install.py clean --dry-run` and then run `uv run install.py clean`.

The installer replaces the Go commands. Use `link`, `clean` and `submodule`
without the former leading dash. It links the entries in `DOTFILES` and
`CONFIGS`, individual agent settings and each skill with a `SKILL.md` manifest.
Development files such as `.venv` stay in the checkout. Existing links to this
checkout's whole `.agents`, `.agents/skills` or `.ipython` directories migrate
to individual links on the next install. Existing Karabiner settings are
preserved. A missing file is copied once and remains after cleanup.

Conflicts are reported and preserved. The installer skips paths beneath foreign
directory links. Check the exit status and output because other entries may
already have been processed. Dry runs leave the managed paths unchanged.
uv itself may populate its cache and project environment.

## Development

See the [Python tooling design](docs/python-design.md) for installation safety,
skill execution and type checking decisions.

One project manages pytest, Ruff and ty for this repository, including skill code
and IPython configuration. Run the following from the repository root.

```sh
uv run ruff format --check .
uv run ruff check .
uv run ty check
uv run pytest
```

Use `uv run ruff format .` to apply formatting. Run `uv run pytest tests/`
for the installer or `uv run pytest .agents/skills/architecture-review/tests/`
for [architecture-review](.agents/skills/architecture-review/README.md).
Installer tests use temporary homes and a fake Git command for submodule updates.
Skill scripts use PEP 723 metadata so uv can run them independently of the
reviewed project's dependencies.
