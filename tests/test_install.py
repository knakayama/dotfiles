"""Exercise mise against the real declarations and a disposable home."""

import json
import os
import subprocess
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = Path(".agents/skills")
KARABINER = Path(".config/karabiner/karabiner.json")
ENTRIES = tomllib.loads((ROOT / "mise.toml").read_text())["dotfiles"]


def mise(*args: str, code: int = 0) -> None:
    result = subprocess.run(["mise", *args], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == code, result.stdout + result.stderr


@pytest.fixture
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for key in list(os.environ):
        if key.startswith(("MISE_", "XDG_")):
            monkeypatch.delenv(key)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("MISE_OFFLINE", "1")
    mise("trust")
    return tmp_path


def test_apply_and_unapply(home: Path) -> None:
    mise("dot", "apply", "--dry-run")
    assert not (home / ".zshrc").is_symlink()
    assert not (home / KARABINER).exists()
    mise("dot", "apply")
    mise("dot", "apply")
    mise("dot", "status")
    mise("dot", "unapply", "--dry-run")
    for target, entry in ENTRIES.items():
        dest = Path(target).expanduser()
        source = ROOT / entry["source"]
        if dest == home / KARABINER:
            assert not dest.is_symlink()
            assert dest.read_bytes() == source.read_bytes()
        else:
            assert dest.readlink() == source
    assert (home / ".config/mise/config.toml").is_symlink()
    assert not (home / ".python-version").exists()
    mise("dot", "unapply", "--yes")
    for target in ENTRIES:
        dest = Path(target).expanduser()
        assert not dest.exists()
        assert not dest.is_symlink()


def test_preserve_conflict(home: Path) -> None:
    dest = home / ".zshrc"
    dest.write_text("personal")
    mise("dot", "apply", code=1)
    assert dest.read_text() == "personal"


def test_preserve_edited_copy(home: Path) -> None:
    dest = home / KARABINER
    mise("dot", "apply")
    dest.write_text("personal")
    mise("dot", "apply")
    mise("dot", "unapply", "--yes", code=1)
    assert dest.read_text() == "personal"
    mise("dot", "unapply", "--yes", "~/.zshrc")
    assert not (home / ".zshrc").is_symlink()
    assert dest.read_text() == "personal"


def test_skills_and_offline_script_from_unrelated_project(home: Path) -> None:
    unrelated = home / SKILLS / "unrelated"
    unrelated.mkdir(parents=True)
    mise("dot", "apply")
    for manifest in (ROOT / SKILLS).glob("*/SKILL.md"):
        assert (home / SKILLS / manifest.parent.name).readlink() == manifest.parent
    project = home / "other-project"
    project.mkdir()
    (project / "pyproject.toml").write_text(
        '[project]\nname="sample"\nversion="1.0"\ndependencies=["unavailable-sample"]\n'
    )
    script = home / SKILLS / "architecture-review/scripts/review-sources.sh"
    output = subprocess.check_output(
        ["sh", script, "list"],
        env={**os.environ, "UV_CACHE_DIR": str(home / "cache")},
        cwd=project,
    )
    assert json.loads(output)["id"] == "sorane"
    assert {p.name for p in project.iterdir()} == {"pyproject.toml"}
    mise("dot", "unapply", "--yes")
    assert unrelated.is_dir()
