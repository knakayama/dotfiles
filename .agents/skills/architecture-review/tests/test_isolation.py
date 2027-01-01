"""Run the documented offline command with a foreign Python search path."""

import os
import shlex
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
    command = next(
        part
        for part in (installed / "SKILL.md").read_text().split("`")
        if part.endswith("scripts/sync-knowledge.py status")
    )
    result = subprocess.run(
        shlex.split(command),
        cwd=installed,
        text=True,
        capture_output=True,
        env={**os.environ, "PYTHONPATH": str(project), "XDG_DATA_HOME": str(tmp_path / "data")},
    )
    assert not marker.exists()
    assert result.returncode == 1
    assert "incomplete: sorane" in result.stderr
