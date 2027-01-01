"""Run the documented offline command with a foreign Python search path."""

import os
import subprocess
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]


def test_offline_status_ignores_pythonpath(tmp_path: Path) -> None:
    project = tmp_path / "other"
    project.mkdir()
    marker = tmp_path / "loaded"
    (project / "sitecustomize.py").write_text(
        f"from pathlib import Path\nPath({str(marker)!r}).touch()\n"
    )
    installed = tmp_path / "installed"
    installed.symlink_to(SKILL)
    result = subprocess.run(
        ["sh", "scripts/review-sources.sh", "status"],
        cwd=installed,
        text=True,
        capture_output=True,
        env={**os.environ, "PYTHONPATH": str(project), "XDG_DATA_HOME": str(tmp_path / "data")},
    )
    assert not marker.exists()
    assert result.returncode == 1
    assert "incomplete: sorane" in result.stderr


def test_launcher_limits_online_setup_to_sync(tmp_path: Path) -> None:
    uv = tmp_path / "uv"
    uv.write_text('#!/bin/sh\nprintf "%s\\n" "${UV_OFFLINE-unset}" "$@"\n')
    uv.chmod(0o700)
    for args in [[], ["status"], ["list", "--profile", "sync"], ["sync", "sorane"]]:
        result = subprocess.check_output(
            ["sh", "scripts/review-sources.sh", *args],
            cwd=SKILL,
            env={"PATH": f"{tmp_path}:/usr/bin:/bin"},
            text=True,
        ).splitlines()
        assert result[0] == ("unset" if args[:1] == ["sync"] else "1")
        assert {"--no-config", "--no-env-file", "--no-project", "--isolated"} <= set(result)
        assert result[result.index("python") :] == [
            "python",
            "-I",
            "scripts/sync-knowledge.py",
            *args,
        ]
