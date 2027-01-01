# Python for development and standalone reviews

[mise](../mise.toml) deploys the dotfiles directly. Python runs the review
CLI and repository checks. The CLI uses only the standard library.

## Keep development tools in the checkout

[mise](../.config/mise/config.toml) selects the uv version both in the
checkout and after installation. Run `mise install uv` to install only uv.
[CI](../.github/workflows/ci.yaml) uses `jdx/mise-action` with
`install_args: uv` to read the same pin. Updating uv requires one edit to
the mise configuration. Node and Go remain optional for Python checks.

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
- pytest discovers both `tests/` and `.agents/skills/*/tests/`. The
  [integration tests](../tests/test_install.py) use the mise executable
  on PATH and temporary home directories. Skill tests use fictional downloads.

## Keep skills independent

Each skill directory gets its own symlink. Relative references resolve
inside the skill, including its tests. For blind evaluations,
[stage a separate packet](../.agents/skills/architecture-review/tests/evaluations/README.md)
so the reviewer cannot read the scoring rubric through that link.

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
