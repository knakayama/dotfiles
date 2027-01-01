"""Exercise the installer against a disposable checkout and home."""

import json
import os
import runpy
import shutil
import subprocess
import sys
from pathlib import Path
from typing import BinaryIO

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = Path(".agents/skills")
KARABINER = Path(".config/karabiner/karabiner.json")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "checkout"
    root.mkdir()
    shutil.copy(ROOT / "install.py", root)
    for name in (
        KARABINER,
        Path(".zshrc"),
        Path(".config/direnv/config"),
        Path(".agents/preferences"),
        SKILLS / "demo/SKILL.md",
        SKILLS / "ignore/info",
    ):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("fixture")
    return root


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "home"
    path.mkdir()
    monkeypatch.setenv("HOME", str(path))
    return path


def run(repo: Path, *args: str, code: int = 0) -> str:
    result = subprocess.run(
        [sys.executable, repo / "install.py", *args],
        cwd=repo.parent,
        capture_output=True,
        text=True,
    )
    assert result.returncode == code, result.stdout + result.stderr
    return result.stdout


def test_link_clean_and_reinstall(repo: Path, home: Path) -> None:
    for ignored in (".venv", ".ruff_cache", ".python-version", ".pytest_cache", ".env"):
        (repo / ignored).touch()
    for action in ("link", "link", "clean", "link"):
        run(repo, action)
        for rel in (".zshrc", ".config/direnv", ".agents/preferences", SKILLS / "demo"):
            target = home / rel
            if action == "clean":
                assert not target.is_symlink()
            else:
                assert target.readlink() == repo / rel
        assert not (home / SKILLS / "ignore").exists()
        assert {p.name for p in home.iterdir()} <= {".agents", ".config", ".zshrc"}
        assert (home / KARABINER).read_text() == "fixture"
        assert not (home / KARABINER).is_symlink()
    assert "linked:" in run(repo, "status")


def test_skills_and_offline_script_from_unrelated_project(repo: Path, home: Path) -> None:
    shutil.copytree(ROOT / SKILLS, repo / SKILLS, dirs_exist_ok=True, symlinks=True)
    unrelated = home / SKILLS / "unrelated"
    unrelated.mkdir(parents=True)
    project = home / "other-project"
    project.mkdir()
    (project / "pyproject.toml").write_text(
        '[project]\nname="sample"\nversion="1.0"\ndependencies=["unavailable-sample"]\n'
    )
    for action in ("link", "link", "clean"):
        run(repo, action)
        for manifest in (repo / SKILLS).glob("*/SKILL.md"):
            link = home / SKILLS / manifest.parent.name
            if action == "clean":
                assert not link.is_symlink()
            else:
                assert link.resolve() == manifest.parent
        assert unrelated.is_dir()
    run(repo, "link")
    script = home / SKILLS / "architecture-review/scripts/review-sources.sh"
    output = subprocess.check_output(
        ["sh", script, "list"],
        env={**os.environ, "UV_CACHE_DIR": str(home / "cache")},
        cwd=project,
    )
    assert json.loads(output)["id"] == "sorane"
    assert {p.name for p in project.iterdir()} == {"pyproject.toml"}


def test_dry_run_and_status(repo: Path, home: Path) -> None:
    assert "missing:" in run(repo, "status")
    assert "dry-run link:" in run(repo, "link", "--dry-run")
    assert not list(home.iterdir())
    run(repo, "link")
    assert "dry-run unlink:" in run(repo, "clean", "--dry-run")
    assert (home / ".zshrc").is_symlink()


@pytest.mark.parametrize("kind", ["file", "directory", "foreign-link", "dangling"])
def test_preserve_conflicts(repo: Path, home: Path, kind: str) -> None:
    path = home / ".zshrc"
    if kind == "directory":
        path.mkdir()
    elif kind == "file":
        path.write_text("personal")
    else:
        other = home / "other"
        if kind == "foreign-link":
            other.touch()
        path.symlink_to(other)
    before = path.lstat()
    assert "conflict:" in run(repo, "link", code=1)
    run(repo, "clean")
    # Reading a symlink can update its access time.
    after = path.lstat()
    assert os.path.samestat(before, after)
    assert after.st_ctime_ns == before.st_ctime_ns
    assert after.st_mtime_ns == before.st_mtime_ns
    if path.is_symlink():
        assert path.readlink() == home / "other"


@pytest.mark.parametrize("legacy", [Path(".agents"), SKILLS])
def test_legacy_directory_link(repo: Path, home: Path, legacy: Path) -> None:
    link = home / legacy
    link.parent.mkdir(exist_ok=True)
    link.symlink_to(os.path.relpath(repo / legacy, link.parent))
    run(repo, "link", "--dry-run")
    assert link.is_symlink()
    run(repo, "link")
    assert link.is_dir()
    assert not link.is_symlink()
    run(repo, "clean")
    assert (repo / SKILLS / "demo/SKILL.md").is_file()


@pytest.mark.parametrize("parent", [".agents", ".agents/skills", ".config"])
def test_foreign_parent(repo: Path, home: Path, parent: str) -> None:
    other = repo.parent / "other"
    other.mkdir()
    link = home / parent
    link.parent.mkdir(exist_ok=True)
    link.symlink_to(other)
    for action in ("link", "clean"):
        assert "blocked:" in run(repo, action, code=1)
        assert not list(other.iterdir())
        assert link.is_symlink()


def test_karabiner_never_overwrites(repo: Path, home: Path) -> None:
    path = home / KARABINER
    path.parent.mkdir(parents=True)
    path.write_text("personal")
    run(repo, "link")
    assert path.read_text() == "personal"
    path.rename(path.with_suffix(".bak"))
    path.symlink_to(home / "absent")
    run(repo, "link")
    assert path.is_symlink()
    assert not (home / "absent").exists()


@pytest.mark.parametrize(
    "rel",
    [Path(".config/rtx"), Path(".ipython"), Path(".ipython/profile_default/ipython_config.py")],
)
def test_retired_links(repo: Path, home: Path, rel: Path) -> None:
    link = home / rel
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(repo / rel)
    run(repo, "link")
    assert link.is_symlink()
    assert str(link) in run(repo, "clean", "--dry-run")
    assert link.is_symlink()
    run(repo, "clean")
    assert not link.is_symlink()
    run(repo, "link")
    assert not link.is_symlink()


@pytest.mark.parametrize("parent", [".ipython", ".ipython/profile_default"])
def test_retired_foreign_parent(repo: Path, home: Path, parent: str) -> None:
    foreign = repo.parent / "foreign"
    foreign.mkdir()
    link = home / parent
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(foreign)
    rel = Path(".ipython/profile_default/ipython_config.py")
    target = home / rel
    target.parent.mkdir(exist_ok=True)
    target.symlink_to(repo / rel)
    run(repo, "clean")
    assert link.is_symlink()
    assert target.is_symlink()


def test_unmanaged_home_directory(repo: Path, home: Path) -> None:
    profile = home / ".ipython"
    profile.mkdir()
    history = profile / "history.sqlite"
    history.write_text("personal")
    for action in ("link", "status", "clean"):
        assert str(profile) not in run(repo, action)
        assert list(profile.iterdir()) == [history]
        assert history.read_text() == "personal"


def test_stale_skill_cleanup(repo: Path, home: Path) -> None:
    run(repo, "link")
    (repo / SKILLS / "demo").rename(repo / SKILLS / "renamed")
    run(repo, "clean")
    assert not (home / SKILLS / "demo").is_symlink()


def test_submodule(repo: Path, home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    git = home / "git"
    git.write_text('#!/bin/sh\npwd\necho "$@"\nexit 7\n')
    git.chmod(0o700)
    monkeypatch.setenv("PATH", str(home))
    assert run(repo, "submodule", code=7).splitlines() == [
        str(repo.resolve()),
        "submodule update --init --recursive",
    ]


@pytest.mark.parametrize("rel", [Path(".zshrc"), Path(".agents")])
def test_redirect_before_parent_cannot_claim_foreign_link(
    repo: Path, home: Path, rel: Path
) -> None:
    foreign = home / "foreign"
    (foreign / "child").mkdir(parents=True)
    (foreign / rel).touch()
    (repo / "redirect").symlink_to(foreign / "child")
    link = home / rel
    link.symlink_to(repo / "redirect" / ".." / rel)
    for action in ("clean", "link"):
        result = subprocess.run([sys.executable, repo / "install.py", action], capture_output=True)
        assert link.is_symlink(), result.stdout
        assert link.samefile(foreign / rel)


@pytest.mark.parametrize("rel", [Path(".zshrc"), Path(".config/direnv"), SKILLS / "demo"])
def test_checkout_alias(repo: Path, home: Path, rel: Path) -> None:
    alias = home / "checkout-alias"
    alias.symlink_to(repo)
    link = home / rel
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(alias / rel)
    run(repo, "link")
    assert link.readlink() == alias / rel
    run(repo, "clean")
    assert not link.is_symlink()
    assert alias.is_symlink()


@pytest.mark.parametrize("rel", [Path(".zshrc"), Path(".config/direnv")])
def test_clean_removed_source(repo: Path, home: Path, rel: Path) -> None:
    run(repo, "link")
    (repo / rel).rename(repo / "removed")
    link = home / rel
    assert f"dry-run unlink: {link}" in run(repo, "clean", "--dry-run")
    assert link.is_symlink()
    run(repo, "clean")
    assert not link.is_symlink()


def test_karabiner_interrupted_copy(
    repo: Path, home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def interrupt(src: BinaryIO, dst: BinaryIO) -> None:
        dst.write(src.read(1))
        raise OSError("interrupted")

    manage = runpy.run_path(str(repo / "install.py"))["manage"]
    dest = home / KARABINER
    with monkeypatch.context() as patch:
        patch.setattr(shutil, "copyfileobj", interrupt)
        with pytest.raises(OSError, match="interrupted"):
            manage(repo, home, "link")
    assert not list(dest.parent.iterdir())
    run(repo, "link")
    assert dest.read_bytes() == (repo / KARABINER).read_bytes()


def test_karabiner_concurrent_creator(
    repo: Path, home: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dest = home / KARABINER

    def concurrent_copy(src: BinaryIO, dst: BinaryIO) -> None:
        dst.write(src.read())
        dest.write_text("personal")

    manage = runpy.run_path(str(repo / "install.py"))["manage"]
    monkeypatch.setattr(shutil, "copyfileobj", concurrent_copy)
    with pytest.raises(FileExistsError):
        manage(repo, home, "link")
    assert list(dest.parent.iterdir()) == [dest]
    assert dest.read_text() == "personal"


@pytest.mark.parametrize("parent", [".aws", ".aws/cli"])
def test_clean_skips_foreign_parent_of_absent_source(repo: Path, home: Path, parent: str) -> None:
    foreign = home / "external"
    foreign.mkdir()
    link = home / parent
    link.parent.mkdir(exist_ok=True)
    link.symlink_to(foreign)
    rel = Path(".aws/cli/alias")
    target = home / rel
    target.parent.mkdir(exist_ok=True)
    target.symlink_to(repo / rel)
    run(repo, "link")
    for args in [("clean", "--dry-run"), ("clean",)]:
        assert ".aws" not in run(repo, *args)
        assert target.is_symlink()
        assert link.is_symlink()
    assert not (home / ".zshrc").is_symlink()


@pytest.mark.parametrize(
    "rel",
    [Path(".config/rtx"), Path(".ipython"), Path(".ipython/profile_default/ipython_config.py")],
)
def test_retired_checkout_alias(repo: Path, home: Path, rel: Path) -> None:
    alias = home / "alias"
    alias.symlink_to(repo)
    link = home / rel
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(alias / rel)
    assert f"dry-run unlink: {link}" in run(repo, "clean", "--dry-run")
    assert link.is_symlink()
    run(repo, "clean")
    assert not link.is_symlink()
    assert alias.is_symlink()


def test_active_aws_source_still_reports_foreign_parent(repo: Path, home: Path) -> None:
    source = repo / ".aws/cli/alias"
    source.parent.mkdir(parents=True)
    source.touch()
    foreign = home / "external"
    foreign.mkdir()
    (home / ".aws").symlink_to(foreign)
    for action in ("link", "clean"):
        assert f"blocked: {home / '.aws'}" in run(repo, action, code=1)
        assert not list(foreign.iterdir())


@pytest.mark.parametrize("existing", [True, False])
def test_mise_config_link_and_cleanup(repo: Path, home: Path, existing: bool) -> None:
    rel = Path(".config/mise/config.toml")
    (repo / rel).parent.mkdir(parents=True)
    shutil.copy(ROOT / rel, repo / rel)
    config = home / rel
    extra = config.parent / "conf.d/personal.toml"
    extra.parent.mkdir(parents=True)
    extra.write_text("personal")
    legacy = home / ".config/rtx/config.toml"
    legacy.parent.mkdir()
    legacy.write_text("personal")
    if existing:
        config.write_text("existing")
        assert f"conflict: {config}" in run(repo, "link", code=1)
    else:
        run(repo, "link")
        assert config.readlink() == repo / rel
    run(repo, "clean")
    assert not config.is_symlink()
    if existing:
        assert config.read_text() == "existing"
    else:
        assert not config.exists()
    assert extra.read_text() == legacy.read_text() == "personal"
