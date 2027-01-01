# /// script
# requires-python = ">=3.15"
# dependencies = []
# ///

"""Prepare one fictional review for transfer into an isolated environment."""

import argparse
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = HERE.parents[1]
FILES = (
    "SKILL.md",
    "references/security.md",
    "references/sources.json",
    "scripts/sync-knowledge.py",
    "assets/review-report.md",
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", choices=("maple", "quartz", "cedar"))
    parser.add_argument("destination", type=Path, help="new directory outside Git")
    args = parser.parse_args()
    root = args.destination
    root.mkdir(mode=0o700)
    shutil.copyfile(HERE / "scenarios" / f"{args.scenario}.md", root / "scenario.md")
    for relative in FILES:
        target = root / "architecture-review" / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SKILL / relative, target)
    print(root)


if __name__ == "__main__":
    try:
        main()
    except OSError as error:
        raise SystemExit(str(error)) from error
