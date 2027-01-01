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
)
CONFIGS = ("direnv", "ghostty", "herdr", "nvim", "pgcli", "rtx")
SKILLS = Path(".agents/skills")
KARABINER = Path(".config/karabiner/karabiner.json")
LEGACY = {Path(".agents"), SKILLS}
RETIRED = (Path(".ipython"), Path(".ipython/profile_default/ipython_config.py"))


def links(root: Path, *, include_missing: bool) -> list[Path]:
    paths = [Path(name) for name in DOTFILES]
    paths.extend(Path(".config") / name for name in CONFIGS)
    paths.extend(
        Path(".agents") / p.name for p in (root / ".agents").glob("*") if p.name != "skills"
    )
    paths.extend(SKILLS / p.parent.name for p in (root / SKILLS).glob("*/SKILL.md") if p.is_file())
    return [p for p in paths if include_missing or (root / p).exists()]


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


def manage(root: Path, home: Path, action: str, *, dry_run: bool = False) -> int:
    """Apply one operation, treating legacy directory links as single entries."""
    root, home = root.resolve(), home.resolve(strict=True)
    if root == home:
        raise ValueError("checkout and home must be distinct")
    paths = links(root, include_missing=action == "clean")
    blocked = set()
    virtual = set()
    failed = False

    def report(state: str, path: Path) -> None:
        print(f"{'dry-run ' if dry_run else ''}{state}: {path}")

    # Never traverse a home-side symlink to create or remove a child.
    directories = {
        parent for path in [*paths, KARABINER] for parent in path.parents if parent != Path()
    }
    for rel in sorted(directories | LEGACY):
        if any(parent in blocked for parent in rel.parents):
            continue
        dest = home / rel
        if any(parent in virtual for parent in rel.parents):
            continue
        if rel in LEGACY and points_to(dest, root, rel):
            if action == "status":
                report("legacy", dest)
                blocked.add(rel)
                continue
            report("migrate" if action == "link" else "unlink", dest)
            if not dry_run:
                dest.unlink()
            if action == "clean":
                blocked.add(rel)
            elif dry_run:
                virtual.add(rel)
        elif dest.is_symlink() or (dest.exists() and not dest.is_dir()):
            report("blocked", dest)
            blocked.add(rel)
            failed = True

    if action == "clean":
        # Earlier installers created absolute links. Never follow a retired parent.
        for rel in RETIRED:
            if any((home / parent).is_symlink() for parent in reversed(rel.parents)):
                continue
            dest = home / rel
            if dest.is_symlink() and dest.readlink() == root / rel:
                paths.append(rel)

        # Include removed skills whose manifest no longer exists.
        for directory in (Path(".agents"), SKILLS):
            if directory in blocked or any(p in blocked for p in directory.parents):
                continue
            for entry in (home / directory).glob("*"):
                rel = entry.relative_to(home)
                if rel != SKILLS and points_to(entry, root, rel):
                    paths.append(rel)

    for rel in sorted(set(paths) | {KARABINER}):
        if any(p in blocked for p in rel.parents):
            continue
        dest, source = home / rel, root / rel
        hidden = any(p in virtual for p in rel.parents)
        if rel == KARABINER:
            if action == "clean" or not source.is_file():
                continue
            if dest.is_symlink() or dest.exists():
                report("preserve", dest)
            elif action == "status":
                report("missing", dest)
            else:
                report("copy", dest)
                if not dry_run:
                    copy_once(source, dest)
        elif not hidden and points_to(dest, root, rel):
            if action == "clean":
                report("unlink", dest)
                if not dry_run:
                    dest.unlink()
            else:
                report("linked", dest)
        elif not hidden and (dest.is_symlink() or dest.exists()):
            report("conflict", dest)
            failed |= action != "clean"
        elif action == "link":
            report("link", dest)
            if not dry_run:
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.symlink_to(source)
        elif action == "status":
            report("missing", dest)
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
