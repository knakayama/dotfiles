# One Python project for development, standalone scripts for reviews

The installer and the review skill share a Python toolchain. Contributors can
check both with one command per tool. Users can run an installed skill without
loading the reviewed project's dependencies.

## Keep development tools in the checkout

Moving [the installer](../install.py) from Go to Python removes the Go
compiler requirement. Both the installer and the skill use the standard
library. Git handles submodule updates.

[mise](../.config/mise/conf.d/dotfiles.toml) selects uv. The same file
works in a fresh checkout and as an installed global configuration.
Run `mise install uv` to install only uv. CI reads its version from that
file and uses setup-uv without installing mise, Node or Go. When updating
uv, update the Linux archive checksum in [CI](../.github/workflows/ci.yaml)
as well.

The root [project](../pyproject.toml) requires Python 3.15 or later.
[.python-version](../.python-version) selects 3.15.3 for development.
There is no package to build. `uv sync --locked` installs the development
tools at the versions recorded in [uv.lock](../uv.lock).

Run the [repository checks](../README.md#check-a-change) when changing any
Python file, including skill scripts and tests.

- Ruff requires parameter and return annotations. ty rejects missing type
  arguments, unsound returns, possibly unresolved references, dynamic
  function decorator returns and blanket ignores. Warnings fail the check.
  Scope exceptions to the specific diagnostic and line.
- pytest discovers both `tests/` and `.agents/skills/*/tests/`. Temporary
  homes, a fake Git command and fictional downloads let the tests exercise
  installation and updates without touching a user's files or live services.

## Limit installation to paths the checkout manages

The installer lists home files in `DOTFILES` and configuration directories
in `CONFIGS`. Adding a development file such as `.python-version` cannot
silently add a home link.

Agent settings are discovered individually. Each `.agents/skills/*/SKILL.md`
selects its parent directory for linking. One directory link keeps relative
references intact and exposes the skill's tests alongside its scripts.
For blind evaluations, [stage a separate packet](../.agents/skills/architecture-review/tests/evaluations/README.md)
so the reviewer cannot read the scoring rubric through that link.

The installer checks the exact managed path at the end of a link target,
then resolves the checkout directory before it. This accepts checkout aliases
without collapsing `..` across symlinks or following the final target.
Legacy links to this checkout's `.agents` or `.agents/skills` migrate to
individual entries on install.

An external parent link blocks an active destination. Cleanup separately
looks for stale links to missing files, retired IPython paths and removed
skills. It skips candidates under external links. For example, a symlinked
`~/.aws` does not block cleanup when the checkout has no AWS alias.

Karabiner edits its configuration in place, so the installer copies it only
when missing. It closes a temporary file in the destination directory before
publishing it with a hard link. Interrupted writes leave the destination free
for a retry, and a concurrent creator keeps its file. The filesystem must
support hard links. Cleanup leaves the copy alone. Changes apply per path, so a
conflict can leave a partial installation. Preview changes with `--dry-run`
and rerun after resolving conflicts.

## Run a review without adopting the target project's environment

Use the following command from the trusted skill directory with Python 3.15+
already available.

```sh
sh scripts/review-sources.sh status
```

The [launcher](../.agents/skills/architecture-review/scripts/review-sources.sh)
keeps the Python requirement and uv options in one place. It locates the CLI
relative to itself, so a symlinked installation and a standalone evaluation
packet use the same command.

- `--no-config --no-env-file --no-project` skips uv configuration, dotenv
  files and project discovery.
- `--isolated` creates a temporary environment. Python's `-I` ignores
  `PYTHONPATH` and other `PYTHON*` settings and omits the user site and
  script directory from the import path.
- `UV_OFFLINE=1` keeps uv offline for every command except `sync`.
  The CLI reads local files for `list` and `status`. Only `sync sorane`
  downloads the book.

The [review guide](../.agents/skills/architecture-review/README.md) explains
how to keep profiles and reference material in XDG storage outside Git.
Profiles select sources. Enforce access restrictions separately through
permissions and sandboxing.
