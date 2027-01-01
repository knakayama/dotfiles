"""Manage links from the home directory to this checkout."""

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOTFILES = (
    ".cvimrc",
    ".git-templates",
    ".gitconfig",
    ".ideavimrc",
    ".my.cnf",
    ".myclirc",
    ".psqlrc",
    ".tmux.conf",
    ".zsh",
    ".zsh_alias",
    ".zshrc",
    ".aws/cli/alias",
    ".config/mise/conf.d/dotfiles.toml",
)
CONFIGS = ("direnv", "ghostty", "herdr", "nvim", "pgcli")
SKILLS = Path(".agents/skills")
KARABINER = Path(".config/karabiner/karabiner.json")
LEGACY = {Path(".agents"), SKILLS}
RETIRED = (
    Path(".config/rtx"),
    Path(".ipython"),
    Path(".ipython/profile_default/ipython_config.py"),
)


def declared_links() -> set[Path]:
    return {Path(name) for name in DOTFILES} | {Path(".config") / name for name in CONFIGS}


def active_links(root: Path) -> set[Path]:
    paths = {p for p in declared_links() if (root / p).exists()}
    paths.update(
        Path(".agents") / p.name
        for p in (root / ".agents").glob("*")
        if p.name != "skills" and p.exists()
    )
    paths.update(SKILLS / p.parent.name for p in (root / SKILLS).glob("*/SKILL.md") if p.is_file())
    return paths


def points_to(link: Path, root: Path, rel: Path) -> bool:
    # Resolve only the checkout prefix. The managed suffix may be dangling,
    # and following its final link could claim an unrelated user's link.
    if not link.is_symlink():
        return False
    target = link.parent / link.readlink()
    if target.parts[-len(rel.parts) :] != rel.parts:
        return False
    try:
        return target.parents[len(rel.parts) - 1].resolve(strict=True) == root
    except OSError:
        return False


def copy_once(source: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=dest.parent, delete_on_close=False) as stage:
        with source.open("rb") as src:
            shutil.copyfileobj(src, stage)
        stage.close()
        # Publish without replacing a file created during the copy.
        dest.hardlink_to(stage.name)


def report(state: str, path: Path, *, dry_run: bool) -> None:
    print(f"{'dry-run ' if dry_run else ''}{state}: {path}")


def inspect_parent_directories(
    root: Path, home: Path, paths: set[Path], action: str, *, dry_run: bool
) -> tuple[set[Path], set[Path], bool]:
    blocked: set[Path] = set()
    virtual: set[Path] = set()
    failed = False
    parents = {p for path in paths for p in path.parents if p != Path()}
    for rel in sorted(parents | LEGACY):
        if any(p in blocked or p in virtual for p in rel.parents):
            continue
        dest = home / rel
        if rel in LEGACY and points_to(dest, root, rel):
            if action == "status":
                report("legacy", dest, dry_run=dry_run)
                blocked.add(rel)
                continue
            report("migrate" if action == "link" else "unlink", dest, dry_run=dry_run)
            if not dry_run:
                dest.unlink()
            if action == "clean":
                blocked.add(rel)
            elif dry_run:
                # Preview children as if the legacy link had already been removed.
                virtual.add(rel)
        elif dest.is_symlink() or (dest.exists() and not dest.is_dir()):
            report("blocked", dest, dry_run=dry_run)
            blocked.add(rel)
            failed = True
    return blocked, virtual, failed


def collect_cleanup_targets(root: Path, home: Path, active: set[Path]) -> set[Path]:
    """Consider stale links only under real home directories, from the top down."""

    def accessible(directory: Path) -> bool:
        current = home
        for part in directory.parts:
            current /= part
            if current.is_symlink() or not current.is_dir():
                return False
        return True

    candidates = declared_links() | set(RETIRED)
    for directory in LEGACY:
        if accessible(directory):
            candidates.update(
                entry.relative_to(home)
                for entry in (home / directory).iterdir()
                if entry.is_symlink()
            )
    return {
        rel
        for rel in candidates - active - LEGACY
        if accessible(rel.parent) and points_to(home / rel, root, rel)
    }


def manage_link(
    root: Path, home: Path, rel: Path, action: str, *, dry_run: bool, hidden: bool
) -> bool:
    """Return whether a conflict prevented the requested operation."""
    dest, source = home / rel, root / rel
    if not hidden and points_to(dest, root, rel):
        if action == "clean":
            report("unlink", dest, dry_run=dry_run)
            if not dry_run:
                dest.unlink()
        else:
            report("linked", dest, dry_run=dry_run)
    elif not hidden and (dest.is_symlink() or dest.exists()):
        report("conflict", dest, dry_run=dry_run)
        return action != "clean"
    elif action == "link":
        report("link", dest, dry_run=dry_run)
        if not dry_run:
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.symlink_to(source)
    elif action == "status":
        report("missing", dest, dry_run=dry_run)
    return False


def manage_karabiner(root: Path, home: Path, action: str, *, dry_run: bool) -> None:
    dest, source = home / KARABINER, root / KARABINER
    if dest.is_symlink() or dest.exists():
        report("preserve", dest, dry_run=dry_run)
    elif action == "status":
        report("missing", dest, dry_run=dry_run)
    else:
        report("copy", dest, dry_run=dry_run)
        if not dry_run:
            copy_once(source, dest)


def manage(root: Path, home: Path, action: str, *, dry_run: bool = False) -> int:
    root, home = root.resolve(), home.resolve(strict=True)
    if root == home:
        raise ValueError("checkout and home must be distinct")
    paths = active_links(root)
    if action != "clean" and (root / KARABINER).is_file():
        paths.add(KARABINER)
    blocked, virtual, failed = inspect_parent_directories(
        root, home, paths, action, dry_run=dry_run
    )
    if action == "clean":
        paths.update(collect_cleanup_targets(root, home, paths))
    for rel in sorted(paths):
        if any(p in blocked for p in rel.parents):
            continue
        if rel == KARABINER:
            manage_karabiner(root, home, action, dry_run=dry_run)
        else:
            hidden = any(p in virtual for p in rel.parents)
            failed |= manage_link(root, home, rel, action, dry_run=dry_run, hidden=hidden)
    return int(failed)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    for action in ("link", "clean"):
        commands.add_parser(action).add_argument("--dry-run", action="store_true")
    commands.add_parser("status")
    commands.add_parser("submodule")
    args = parser.parse_args()
    if args.action == "submodule":
        return subprocess.run(
            ["git", "submodule", "update", "--init", "--recursive"], cwd=ROOT
        ).returncode
    return manage(ROOT, Path.home(), args.action, dry_run=getattr(args, "dry_run", False))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError) as error:
        sys.exit(str(error))
