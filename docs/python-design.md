# One Python project for development, standalone scripts for reviews

The installer and the review skill share a Python toolchain. Contributors can
check both with one command per tool. Users can run an installed skill without
loading the reviewed project's dependencies.

## Keep development tools in the checkout

Moving [the installer](../install.py) from Go to Python removes the Go
compiler requirement. Both the installer and the skill use the standard
library. Git handles submodule updates.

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
Cleanup includes missing entries in the managed lists and removed skills.
It skips foreign parent links to avoid writing through them.
Legacy links to this checkout's `.agents` or
`.agents/skills` migrate to individual entries on install.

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
uv run --offline --no-config --no-env-file --no-project --isolated --python '>=3.15' python -I scripts/sync-knowledge.py status
```

The scripts declare their requirements in [PEP 723](https://peps.python.org/pep-0723/)
metadata for direct uv execution. The review command explicitly selects Python
and its empty environment so isolation applies before Python imports any code.

- `--no-config --no-env-file --no-project` skips uv configuration, dotenv
  files and project discovery.
- `--isolated` creates a temporary environment. Python's `-I` ignores
  `PYTHONPATH` and other `PYTHON*` settings and omits the user site and
  script directory from the import path.
- `--offline` limits uv's network access. The script reads local files for
  `status` and downloads the book only on an explicit `sync sorane`.

The [review guide](../.agents/skills/architecture-review/README.md) explains
how to keep profiles and reference material in XDG storage outside Git.
Profiles select sources. Enforce access restrictions separately through
permissions and sandboxing.
