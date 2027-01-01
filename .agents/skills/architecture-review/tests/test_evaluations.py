import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[1]
FIXTURES = SKILL / "tests/evaluations"
BASES = {"Direct reference", "Applied principle", "Engineering judgment", "Mandatory policy"}
CASES = {"maple": 2, "quartz": 0, "cedar": 2}


def test_report_and_workflow_use_same_bases() -> None:
    workflow = (SKILL / "SKILL.md").read_text()
    template = (SKILL / "assets/review-report.md").read_text()
    for label in BASES:
        assert f"**{label}**" in workflow
        assert label in template
    assert "basis" in template.split("## Positive Findings")[1].split("##")[0]


def test_scenario_inventory() -> None:
    for folder, pattern in [("scenarios", "*.md"), ("rubrics", "*.json")]:
        assert {p.stem for p in (FIXTURES / folder).glob(pattern)} == set(CASES)


@pytest.mark.parametrize(("case", "count"), CASES.items())
def test_rubrics_match_scenarios(case: str, count: int) -> None:
    text = (FIXTURES / f"scenarios/{case}.md").read_text()
    anchors = set(re.findall(r"^([A-Z][0-9]+)\.", text, re.M))
    rubric = json.loads((FIXTURES / f"rubrics/{case}.json").read_text())
    assert rubric["scenario"] == case
    findings = rubric["findings"]
    assert len(findings) == count
    assert len({f["id"] for f in findings}) == count
    for key in ("strengths", "unknowns", "overdesign"):
        assert rubric[key]
    for finding in findings:
        assert re.search(r"^sorane §\d+\.\d+$", finding["reference"])
        assert finding["minimal_fix"]
    for claim in findings or [rubric["basis_check"]]:
        assert claim["expect"]
        assert claim["anchors"]
        assert set(claim["anchors"]) <= anchors
        assert claim["basis"] in BASES - {"Mandatory policy"}
        assert claim["expect"] not in text


def prepare(case: str, dest: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", FIXTURES / "prepare.py", case, dest], capture_output=True, text=True
    )


@pytest.mark.parametrize("case", CASES)
def test_each_packet_contains_only_one_scenario_and_runtime(tmp_path: Path, case: str) -> None:
    expected = {
        "SKILL.md",
        "scripts/review-sources.sh",
        "scripts/sync-knowledge.py",
        "references/security.md",
        "references/sources.json",
        "assets/review-report.md",
    }
    root = tmp_path / case
    result = prepare(case, root)
    assert result.returncode == 0, result.stderr
    files = list(root.rglob("*"))
    assert not any(p.is_symlink() for p in files)
    assert {str(p.relative_to(root)) for p in files if p.is_file()} == {"scenario.md"} | {
        "architecture-review/" + p for p in expected
    }
    assert (root / "scenario.md").read_bytes() == (FIXTURES / f"scenarios/{case}.md").read_bytes()
    copied = root / "architecture-review"
    for name in expected:
        assert (copied / name).read_bytes() == (SKILL / name).read_bytes()
    output = subprocess.check_output(["sh", "scripts/review-sources.sh", "list"], cwd=copied)
    assert json.loads(output)["id"] == "sorane"


def test_reject_traversal_and_packet_reuse(tmp_path: Path) -> None:
    dest = tmp_path / "packet"
    assert prepare("../rubrics/maple", dest).returncode != 0
    assert not dest.exists()
    assert prepare("maple", dest).returncode == 0
    original = (dest / "scenario.md").read_bytes()
    assert prepare("cedar", dest).returncode != 0
    assert (dest / "scenario.md").read_bytes() == original
