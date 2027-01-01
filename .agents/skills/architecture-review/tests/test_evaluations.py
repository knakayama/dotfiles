import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
FIXTURES = SKILL / "tests/evaluations"
BASES = {"Direct reference", "Applied principle", "Engineering judgment", "Mandatory policy"}
CASES = {"maple": 2, "quartz": 0, "cedar": 2}


class EvaluationTest(unittest.TestCase):
    def test_report_and_workflow_use_same_bases(self):
        workflow = (SKILL / "SKILL.md").read_text()
        template = (SKILL / "assets/review-report.md").read_text()
        for label in BASES:
            self.assertIn(f"**{label}**", workflow)
            self.assertIn(label, template)
        self.assertIn("basis", template.split("## Positive Findings")[1].split("##")[0])

    def test_rubrics_match_scenarios(self):
        for folder, pattern in [("scenarios", "*.md"), ("rubrics", "*.json")]:
            self.assertEqual({p.stem for p in (FIXTURES / folder).glob(pattern)}, set(CASES))
        for case, count in CASES.items():
            with self.subTest(case=case):
                text = (FIXTURES / f"scenarios/{case}.md").read_text()
                anchors = set(re.findall(r"^([A-Z][0-9]+)\.", text, re.M))
                rubric = json.loads((FIXTURES / f"rubrics/{case}.json").read_text())
                self.assertEqual(rubric["scenario"], case)
                findings = rubric["findings"]
                self.assertEqual(len(findings), count)
                self.assertEqual(len({f["id"] for f in findings}), count)
                for key in ("strengths", "unknowns", "overdesign"):
                    self.assertTrue(rubric[key])
                for finding in findings:
                    self.assertRegex(finding["reference"], r"^sorane §\d+\.\d+$")
                    self.assertTrue(finding["minimal_fix"])
                for claim in findings or [rubric["basis_check"]]:
                    self.assertTrue(claim["expect"])
                    self.assertTrue(claim["anchors"])
                    self.assertLessEqual(set(claim["anchors"]), anchors)
                    self.assertIn(claim["basis"], BASES - {"Mandatory policy"})
                    self.assertNotIn(claim["expect"], text)

    def prepare(self, case, dest):
        return subprocess.run([sys.executable, FIXTURES / "prepare.py", case, dest],
                              capture_output=True, text=True)

    def test_each_packet_contains_only_one_scenario_and_runtime(self):
        expected = {"SKILL.md", "scripts/sync-knowledge.py", "references/security.md",
                    "references/sources.json", "assets/review-report.md"}
        with tempfile.TemporaryDirectory() as tmp:
            for case in CASES:
                root = Path(tmp) / case
                result = self.prepare(case, root)
                self.assertEqual(result.returncode, 0, result.stderr)
                files = list(root.rglob("*"))
                self.assertFalse(any(p.is_symlink() for p in files))
                self.assertEqual({str(p.relative_to(root)) for p in files if p.is_file()},
                                 {"scenario.md"} | {"architecture-review/" + p for p in expected})
                self.assertEqual((root / "scenario.md").read_bytes(),
                                 (FIXTURES / f"scenarios/{case}.md").read_bytes())
                copied = root / "architecture-review"
                for name in expected:
                    self.assertEqual((copied / name).read_bytes(), (SKILL / name).read_bytes())
                output = subprocess.check_output(
                    [sys.executable, "scripts/sync-knowledge.py", "list"], cwd=copied)
                self.assertEqual(json.loads(output)["id"], "sorane")

    def test_reject_traversal_and_packet_reuse(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "packet"
            self.assertNotEqual(self.prepare("../rubrics/maple", dest).returncode, 0)
            self.assertFalse(dest.exists())
            self.assertEqual(self.prepare("maple", dest).returncode, 0)
            original = (dest / "scenario.md").read_bytes()
            self.assertNotEqual(self.prepare("cedar", dest).returncode, 0)
            self.assertEqual((dest / "scenario.md").read_bytes(), original)
