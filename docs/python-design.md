# Python tooling design

## One development environment

The installer and the architecture review scripts use the Python standard
library. Moving the installer from Go to Python lets contributors use one
toolchain for both. Git still handles submodules. The installer itself needs
no Go compiler.

The root [pyproject.toml](../pyproject.toml) declares Python 3.15 as the
minimum. [.python-version](../.python-version) pins 3.15.3 for development.
uv manages a non-package project with an empty runtime dependency list.
[uv.lock](../uv.lock) records the development tools and their dependencies.
Run `uv sync --locked` in the checkout to reproduce the development environment.

## Installation and ownership

Run [install.py](../install.py) from the checkout with `uv run install.py`
and a subcommand. The old Go flags become subcommands such as
`link`, `clean` and `submodule`. Use `status` to inspect the current state.

- Explicit lists select home files and configuration directories. This keeps
  project files and the virtual environment out of the home directory.
- Agent settings are linked individually. Each direct child of
  `.agents/skills/` with a `SKILL.md` gets one directory link. This keeps
  relative references intact and makes tests visible through the link.
  Tests are only run explicitly. IPython gets a single configuration file.
- `link` migrates legacy links to this checkout's whole `.agents`,
  `.agents/skills` and `.ipython` directories. Foreign parent links block
  traversal. `clean` compares immediate link targets with checkout paths,
  including links to removed skills. It preserves unrelated files and links.
- Karabiner owns its writable configuration after the initial copy. Neither
  repeated installs nor cleanup replace that file.

Changes apply per path. A conflict can leave other entries already linked.
Preview with `link --dry-run` or `clean --dry-run`, resolve reported conflicts
and rerun. A preview protects managed paths. uv may still update its cache
and virtual environment.

## Running a skill from another project

The working directory during a review may belong to an unrelated project.
A plain `uv run` can discover that project's dependencies. The review CLI and
evaluation helper declare their own Python requirement and empty dependency
list using [PEP 723](https://peps.python.org/pep-0723/) inline metadata.
uv runs each script independently. Repository checks still cover both scripts.

From a trusted installed skill directory, with a compatible Python already
available, inspect the snapshot without fetching anything.

```sh
uv run --offline --no-config scripts/sync-knowledge.py status
```

`--no-config` disables uv configuration discovery. The script locates the
public registry relative to its resolved file path, including through a
directory link. Only an explicit `sync sorane` downloads the book. Sync
verifies the staged snapshot's chapter, index and section files before
replacing the current pointer. Reviews can then read selected line ranges.

The default selection uses public references only. An explicit profile may
select private files from XDG storage outside Git. Missing required policies
leave a review incomplete. Profile selection cannot enforce access control.
See the [skill guide](../.agents/skills/architecture-review/README.md) for
storage, permissions and evaluation instructions.

## Quality checks

Run these commands from the checkout.

| Command | What it checks |
| --- | --- |
| `uv run ruff format --check .` | Consistent formatting |
| `uv run ruff check .` | Function annotations, imports, common bugs, pytest conventions, modernization, simplifications, comprehensions, paths and unused suppressions |
| `uv run ty check` | Static types across the installer, skills, tests and IPython configuration |
| `uv run pytest` | Installer tests and each skill's tests, including those under hidden directories |

Ruff's `ANN` rules require parameter and return annotations. ty treats
blanket ignores, dynamic function decorator returns, missing type arguments,
possibly unresolved references and unsound returns as errors. Warnings also
fail the command. Keep exceptions local and specific, as with IPython's
injected `get_config` name.

Type annotations describe validated data. The review CLI checks JSON fields
at runtime before constructing typed source records. Only selected local
records contribute metadata to the output. pytest uses temporary homes and
fictional downloads to exercise these boundaries. Blind review evaluations
measure agent judgment separately from deterministic tests.
