# My Dotfiles

Use [mise](https://mise.jdx.dev/dotfiles.html) to preview and deploy the
[declared dotfiles](mise.toml) on macOS or Linux. Installation needs Git
and mise. CI tests mise 2026.12.23.

## Preview and install

From the checkout, review `mise.toml` and the [global tool versions](.config/mise/config.toml).
Check that parent directories such as `~/.config`, `~/.agents` and
`~/.agents/skills` point where you expect. **mise follows parent symlinks**
during installation and removal. Replace any old whole-directory links to
this checkout with real directories before installing individual entries.

```sh
mise trust
mise dot status
mise dot apply --dry-run
```

Review the full preview. mise combines project and global declarations.
To limit an operation, append the target paths, for example
`mise dot apply ~/.zshrc`. Resolve conflicts before applying. Avoid
`--force`, which can replace personal files.

```sh
mise install sheldon
mise dot apply
```

Start a new Zsh session. mise makes Sheldon available before plugins load.
Sheldon downloads the [configured plugins](.config/sheldon/plugins.toml)
on first use. Run `sheldon lock --update` to refresh unpinned plugins.
To upgrade zsh-autocomplete, change its tag in that file and run
`sheldon lock`. Press Tab to insert the first suggestion or Down to
select another. Ctrl+P and Ctrl+N still search history.

See [Engineering skills](docs/engineering-skills.md) to activate engineering
mode or add a skill. For standalone installation and Sorane setup, see the
[architecture review guide](.agents/skills/architecture-review/README.md).

## Remove dotfiles

**An unrestricted unapply can delete an unchanged Karabiner configuration**
and affect other active mise declarations. The initial copy only runs when
the file is missing. mise refuses to remove an edited copy by default.

Preview all removals, then specify just the targets you want to remove.

```sh
mise dot unapply --dry-run
mise dot unapply ~/.zshrc ~/.config/nvim
```

Run `mise dot unapply` without targets only if you intend to remove everything
in the preview.

## Check a change

With mise activated, install uv and run Ruff, ty and pytest.

```sh
mise install uv
uv sync --locked
mise run check
```

Use `mise run format` to apply formatting and `mise run test` to run the skill tests.
See the [Python design](docs/python-design.md)
for the development environment and review isolation.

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
