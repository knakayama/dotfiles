"""Keep skill identity, installation and discovery in sync."""

import re
import tomllib
from pathlib import Path

import pytest
import yaml

MODE = Path(__file__).resolve().parents[1]
SKILLS = MODE.parent
ROOT = SKILLS.parents[1]
NAMES = {path.parent.name for path in SKILLS.glob("*/SKILL.md")}


@pytest.mark.parametrize("name", sorted(NAMES))
def test_skill_metadata_and_invocation(name: str) -> None:
    directory = SKILLS / name
    start, header, body = (directory / "SKILL.md").read_text().split("---\n", 2)
    assert not start
    assert body.strip()
    fields = yaml.safe_load(header)
    assert fields["name"] == name
    assert isinstance(fields["description"], str)
    assert fields["description"].strip()

    explicit = name == MODE.name or (
        name.startswith("principle-") and name != "principle-core-message-writing"
    )
    metadata = fields.get("metadata", {})
    config = directory / "agents/openai.yaml"
    policy = yaml.safe_load(config.read_text()).get("policy", {}) if config.exists() else {}
    assert metadata.get("opencode/autoinvoke", "true") == ("false" if explicit else "true")
    assert policy.get("allow_implicit_invocation", True) is (not explicit)


def test_mise_skill_links() -> None:
    entries = tomllib.loads((ROOT / "mise.toml").read_text())["dotfiles"]
    links = {
        target: entry["source"]
        for target, entry in entries.items()
        if target.startswith("~/.agents/skills/")
    }
    assert links == {f"~/.agents/skills/{name}": f".agents/skills/{name}" for name in NAMES}


def test_mode_routes() -> None:
    mode = (MODE / "SKILL.md").read_text()
    # Routing targets are inline code in table rows. Ignore examples in prose.
    rows = "\n".join(line for line in mode.splitlines() if line.lstrip().startswith("|"))
    references = set(re.findall(r"`([a-z0-9-]+)`", rows))
    assert references - {"open-github-pr"} == NAMES - {MODE.name}
