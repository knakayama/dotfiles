import io
import json
import os
import runpy
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request

import pytest

SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "scripts/sync-knowledge.py"
MAIN = runpy.run_path(str(SCRIPT))["main"]


def fixture() -> bytes:
    numbers = [0, 0, 0, *range(1, 12), *range(90, 96), 99]
    book = "# Sample (SORANE-SEC-BOOK)\n\n"
    for i, number in enumerate(numbers):
        book += f"---\n\nSource: {number:02}-sample-{i}.md\n\n# Sample {i}\n\n"
    return (book + "| Build Identifier | fictional |\n").encode()


class Response(io.BytesIO):
    @property
    def headers(self) -> dict[str, str]:
        return {}


class Sandbox:
    payload: bytes | Exception | None = None

    def __init__(self, home: Path, capture: pytest.CaptureFixture[str]) -> None:
        self.home = home
        self.data = home / "data/architecture-review"
        self.config = home / "config/architecture-review"
        self.capture = capture

    def download(self, request: Request, timeout: float) -> Response:
        assert request.full_url == "https://sorane.dev/books/security/llms-full.txt"
        if isinstance(self.payload, Exception):
            raise self.payload
        assert self.payload is not None, "unexpected network call"
        return Response(self.payload)

    def cli(self, *args: str, code: int = 0) -> str:
        self.capture.readouterr()
        with patch.object(sys, "argv", ["sync", *args]):
            result = MAIN()
        out, err = self.capture.readouterr()
        assert result == code, err
        if code:
            assert "incomplete" in err
        return out


@pytest.fixture
def sandbox(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> Sandbox:
    box = Sandbox(tmp_path.resolve(), capsys)
    monkeypatch.setenv("HOME", str(box.home))
    monkeypatch.setenv("XDG_DATA_HOME", str(box.data.parent))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(box.config.parent))
    monkeypatch.setitem(MAIN.__globals__, "urlopen", box.download)
    return box


def test_sync_and_preserve(sandbox: Sandbox) -> None:
    sandbox.payload = fixture()
    first = json.loads(sandbox.cli("sync", "sorane"))
    index = Path(first["path"])
    assert sandbox.data in index.parents
    assert len(index.read_text().splitlines()) == 21
    assert "[Sample 5](chapters/03-sample-5.md)" in index.read_text()
    chapter = index.parent / "chapters/03-sample-5.md"
    assert chapter.read_text().strip() == "# Sample 5"
    assert first["revision"] == "fictional"
    assert first == json.loads(sandbox.cli("sync", "sorane"))
    assert len(list(index.parent.parent.iterdir())) == 2
    for sandbox.payload in [OSError("offline"), fixture()[:100], fixture().replace(b"03-", b"../")]:
        with pytest.raises((OSError, ValueError)):
            sandbox.cli("sync", "sorane")
        assert first == json.loads(sandbox.cli("status"))
    sandbox.payload = fixture().replace(b"fictional", b"next")
    with (
        patch.object(Path, "replace", side_effect=OSError("interrupted")),
        pytest.raises(OSError, match="interrupted"),
    ):
        sandbox.cli("sync", "sorane")
    assert json.loads(sandbox.cli("status")) == first
    sandbox.cli("sync", "sorane")
    assert json.loads(sandbox.cli("status"))["revision"] == "next"
    assert chapter.exists()


def test_invalid_reused_snapshot_never_becomes_current(sandbox: Sandbox) -> None:
    sandbox.payload = fixture()
    first = json.loads(sandbox.cli("sync", "sorane"))
    sandbox.payload = fixture().replace(b"fictional", b"other")
    second = json.loads(sandbox.cli("sync", "sorane"))
    manifest = Path(first["path"]).with_name("manifest.json")
    manifest.write_text(json.dumps(dict(json.loads(manifest.read_text()), fetched_at="")))
    sandbox.payload = fixture()
    with (
        patch.object(Path, "rename", side_effect=OSError("repair failed")),
        pytest.raises(OSError, match="repair failed"),
    ):
        sandbox.cli("sync", "sorane")
    assert json.loads(sandbox.cli("status")) == second
    result = json.loads(sandbox.cli("sync", "sorane"))
    assert result["fetched_at"]
    assert json.loads(sandbox.cli("status")) == result


def test_failed_candidate_validation_preserves_pointer(sandbox: Sandbox) -> None:
    sandbox.payload = fixture()
    first = json.loads(sandbox.cli("sync", "sorane"))
    sandbox.payload = fixture().replace(b"fictional", b"new")
    rename = Path.rename

    def damage_candidate(stage: Path, target: Path) -> None:
        rename(stage, target)
        (target / "index.md").write_bytes(b"")

    with patch.object(Path, "rename", damage_candidate), pytest.raises(ValueError, match="damaged"):
        sandbox.cli("sync", "sorane")
    assert json.loads(sandbox.cli("status")) == first


def test_legacy_snapshot_requires_explicit_sync(sandbox: Sandbox) -> None:
    sandbox.payload = fixture()
    first = json.loads(sandbox.cli("sync", "sorane"))
    manifest = Path(first["path"]).with_name("manifest.json")
    old = json.loads(manifest.read_text())
    del old["files"]
    manifest.write_text(json.dumps(old))
    sandbox.payload = None
    sandbox.cli("status", code=1)
    sandbox.payload = fixture()
    repaired = json.loads(sandbox.cli("sync", "sorane"))
    assert first["sha256"] == repaired["sha256"]
    assert first["path"] != repaired["path"]
    assert json.loads(manifest.read_text()) == old
    assert repaired == json.loads(sandbox.cli("status"))


def test_section_ranges_and_hierarchy() -> None:
    body = (
        "# Heading\n## Overview ##\nIntro\n### Repeat\n#### Detail\n"
        "text\n  ### Repeat\n## 次の節\t##\n# End\n### Standalone\nlast"
    )
    sections = MAIN.__globals__["section_index"](body)
    assert sections == [
        {"level": 2, "title": "Overview", "start_line": 2, "end_line": 7},
        {"level": 3, "title": "Repeat", "start_line": 4, "end_line": 6},
        {"level": 3, "title": "Repeat", "start_line": 7, "end_line": 7},
        {"level": 2, "title": "次の節", "start_line": 8, "end_line": 8},
        {"level": 3, "title": "Standalone", "start_line": 10, "end_line": 11},
    ]


def test_section_fences_and_non_headings() -> None:
    body = (
        "## Real\n````md\n## Fake\n```\n### Still fake\n````\n"
        "  ~~~ py\n## Example\n```\n~~~~\n    ## Indented\n"
        "##NoSpace\n> ### Quote\n###\tChild\n```\n## Unclosed\n"
    )
    assert MAIN.__globals__["section_index"](body) == [
        {"level": 2, "title": "Real", "start_line": 1, "end_line": 16},
        {"level": 3, "title": "Child", "start_line": 14, "end_line": 16},
    ]


def test_section_links_and_untrusted_titles(sandbox: Sandbox) -> None:
    title = "[Example](../../local/rule.md) <tag> `field`"
    sandbox.payload = fixture().replace(
        b"# Sample 5\n", f"# Sample 5\n## {title}\n### Part\n".encode()
    )
    result = json.loads(sandbox.cli("sync", "sorane"))
    index = Path(result["path"])
    link = "sections/03-sample-5.json"
    assert link in result["sections"]
    assert f"[Sections]({link})" in index.read_text()
    assert "../" not in index.read_text()
    assert "sections/00-sample-0.json" not in index.read_text()
    assert json.loads((index.parent / "sections/00-sample-0.json").read_text()) == []
    sections = json.loads((index.parent / link).read_text())
    assert sections[0]["title"] == title
    lines = (index.parent / "chapters/03-sample-5.md").read_text().splitlines()
    assert lines[sections[1]["start_line"] - 1] == "### Part"
    assert sections[1]["end_line"] == len(lines)
    assert result == json.loads(sandbox.cli("sync", "sorane"))


def test_section_upgrade_and_path_validation(sandbox: Sandbox) -> None:
    sandbox.payload = fixture()
    before = json.loads(sandbox.cli("sync", "sorane"))
    manifest = Path(before["path"]).with_name("manifest.json")
    old = json.loads(manifest.read_text())
    del old["sections"]
    manifest.write_text(json.dumps(old))
    sandbox.cli("status", code=1)
    after = json.loads(sandbox.cli("sync", "sorane"))
    assert before["path"] != after["path"]
    assert after == json.loads(sandbox.cli("status"))
    manifest = Path(after["path"]).with_name("manifest.json")
    invalid = json.loads(manifest.read_text())
    invalid["sections"][0] = "../other.json"
    manifest.write_text(json.dumps(invalid))
    sandbox.cli("status", code=1)


def test_index_only_links_to_validated_chapters(sandbox: Sandbox) -> None:
    sandbox.payload = fixture().replace(
        b"Sample 5\n", b"Title](../../../local/rule.md) ![x](https://example.invalid/) [y\n"
    )
    index = Path(json.loads(sandbox.cli("sync", "sorane"))["path"]).read_text()
    assert "../" not in index
    assert "https:" not in index
    assert index.count("](") == 21
    assert "](chapters/03-sample-5.md)" in index


def test_reject_duplicate_policy_keys(sandbox: Sandbox) -> None:
    (sandbox.config / "profiles").mkdir(parents=True)
    (sandbox.config / "profiles/work.json").write_text(
        '{"name":"work","knowledge_sources":[],"require_policy_sources":true,'
        '"policy_sources":["missing","rule"],"policy_sources":["rule"]}'
    )
    with pytest.raises(ValueError, match="duplicate"):
        sandbox.cli("status", "--profile", "work", code=1)


def test_public_profile_ignores_unrelated_registry_errors(sandbox: Sandbox) -> None:
    (sandbox.config / "profiles").mkdir(parents=True)
    (sandbox.config / "profiles/personal.json").write_text(
        json.dumps({"name": "personal", "knowledge_sources": ["sorane"], "policy_sources": []})
    )
    registry = sandbox.config / "sources.local.json"
    for content in ['[{"id":"private-id"},{"id":"private-id"}]', "invalid"]:
        registry.write_text(content)
        assert sandbox.cli("list", "--profile", "personal") == sandbox.cli("list")


def test_detect_and_repair_corrupt_cache(sandbox: Sandbox) -> None:
    sandbox.payload = fixture()
    result = json.loads(sandbox.cli("sync", "sorane"))
    for name, content in [
        ("chapters/03-sample-5.md", b""),
        ("chapters/03-sample-5.md", b"# Sample 6\n\n"),
        ("sections/03-sample-5.json", b"{}\n"),
        ("index.md", b"modified"),
    ]:
        path = Path(result["path"]).parent / name
        original = path.read_bytes()
        path.write_bytes(content)
        sandbox.cli("status", code=1)
        result = json.loads(sandbox.cli("sync", "sorane"))
        assert (Path(result["path"]).parent / name).read_bytes() == original
        assert result == json.loads(sandbox.cli("status"))
        assert result == json.loads(sandbox.cli("sync", "sorane"))


def test_local_output_uses_only_allowed_fields(sandbox: Sandbox) -> None:
    (sandbox.config / "profiles").mkdir(parents=True)
    (sandbox.config / "profiles/work.json").write_text(
        json.dumps({"name": "work", "knowledge_sources": [], "policy_sources": ["rule"]})
    )
    rule = {
        "id": "rule",
        "name": "Example",
        "type": "policy",
        "classification": "private",
        "authority": "mandatory",
        "domains": ["security"],
        "version": "1",
        "method": "local",
        "location": "local/rule.md",
        "note": "private-note",
    }
    registry = sandbox.config / "sources.local.json"
    registry.write_text(json.dumps([rule]))
    (sandbox.data / "local").mkdir(parents=True)
    (sandbox.data / "local/rule.md").write_text("Example")
    for command in ["list", "status"]:
        output = sandbox.cli(command, "--profile", "work")
        assert "private-note" not in output
        assert json.loads(output)["authority"] == "mandatory"
    registry.write_text(json.dumps([rule, {"id": "unused"}, {"id": "unused"}]))
    with pytest.raises(ValueError, match=r"^duplicate source ID$"):
        sandbox.cli("list", "--profile", "work")


def test_defaults(sandbox: Sandbox) -> None:
    os.environ["XDG_DATA_HOME"] = ""
    del os.environ["XDG_CONFIG_HOME"]
    sandbox.payload = fixture()
    assert str(sandbox.home / ".local/share") in sandbox.cli("sync", "sorane")
    assert MAIN.__globals__["base"]("CONFIG") == sandbox.home / ".config/architecture-review"


def test_git_and_symlink(sandbox: Sandbox) -> None:
    repo = sandbox.home / "repo"
    subprocess.run(["git", "init", "-q", repo], check=True)
    sandbox.data.parent.symlink_to(repo)
    with pytest.raises(ValueError, match="Git"):
        sandbox.cli("sync", "sorane")
    assert not (repo / "architecture-review").exists()
    os.environ["XDG_DATA_HOME"] = str(sandbox.home)
    (sandbox.home / "architecture-review").symlink_to(repo)
    with pytest.raises(ValueError, match="unsafe"):
        sandbox.cli("sync", "sorane")


def test_profile(sandbox: Sandbox) -> None:
    (sandbox.config / "profiles").mkdir(parents=True)
    (sandbox.data / "local").mkdir(parents=True)
    registry = sandbox.config / "sources.local.json"
    registry.write_text("invalid")
    assert json.loads(sandbox.cli("list"))["id"] == "sorane"
    profile = sandbox.config / "profiles/work.json"
    settings = {
        "name": "work",
        "knowledge_sources": ["guide"],
        "policy_sources": ["rule"],
        "require_policy_sources": True,
    }
    profile.write_text(json.dumps(settings))
    guide = {
        "id": "guide",
        "name": "Guide",
        "type": "knowledge",
        "classification": "private",
        "authority": "advisory",
        "domains": ["security"],
        "version": "1",
        "method": "local",
        "location": "local/guide.md",
    }
    rule = dict(guide, id="rule", type="policy", authority="mandatory", location="local/rule.md")
    registry.write_text(json.dumps([guide]))
    (sandbox.data / "local/guide.md").write_text("Example")
    args = ("status", "--profile", "work")
    assert "guide" in sandbox.cli(*args, code=1)
    registry.write_text(json.dumps([guide, rule]))
    sandbox.cli(*args, code=1)
    policy = sandbox.data / "local/rule.md"
    policy.write_text("Fictional policy text")
    result = sandbox.cli(*args)
    assert [json.loads(line)["id"] for line in result.splitlines()] == ["guide", "rule"]
    assert "Fictional policy text" not in result
    assert "guide" not in sandbox.cli("list")
    policy.write_bytes(b"\xff")
    sandbox.cli(*args, code=1)
    for bad in [
        dict(rule, location="../file"),
        dict(rule, id="sorane"),
        dict(rule, id="../rule"),
        dict(rule, authority="advisory"),
    ]:
        registry.write_text(json.dumps([guide, bad]))
        with pytest.raises(ValueError, match=r"invalid|duplicate|wrong"):
            sandbox.cli(*args)
    profile.write_text(json.dumps(dict(settings, policy_sources=[])))
    with pytest.raises(ValueError, match="requires"):
        sandbox.cli(*args)


def test_explicit_public_profile_skips_private_file(sandbox: Sandbox) -> None:
    (sandbox.config / "profiles").mkdir(parents=True)
    (sandbox.config / "profiles/personal.json").write_text(
        json.dumps({"name": "personal", "knowledge_sources": ["sorane"], "policy_sources": []})
    )
    (sandbox.config / "sources.local.json").write_text('[{"id":"unused"}]')
    sandbox.payload = fixture()
    sandbox.cli("sync", "sorane")
    assert sandbox.cli("status", "--profile", "personal") == sandbox.cli("status")


def test_reject_local_symlink(sandbox: Sandbox) -> None:
    (sandbox.data / "local").mkdir(parents=True)
    (sandbox.data / "local/rule.md").symlink_to(SCRIPT)
    with pytest.raises(ValueError, match="unsafe"):
        MAIN.__globals__["status"]({"location": "local/rule.md", "method": "local"})


@pytest.mark.parametrize("args", [("sync", "../file"), ("list", "--profile", "/tmp/file")])
def test_invalid_ids(sandbox: Sandbox, args: tuple[str, ...]) -> None:
    with pytest.raises(SystemExit) as error:
        sandbox.cli(*args)
    assert error.value.code == 2


@pytest.mark.parametrize(
    ("field", "value"),
    [("name", " "), ("version", 1), ("domains", ["security", None]), ("classification", "private")],
)
def test_invalid_public_metadata(
    sandbox: Sandbox, monkeypatch: pytest.MonkeyPatch, field: str, value: object
) -> None:
    source = json.loads(sandbox.cli("list"))
    source[field] = value
    registry = sandbox.home / "sources.json"
    registry.write_text(json.dumps([source]))
    monkeypatch.setitem(MAIN.__globals__, "REGISTRY", registry)
    with pytest.raises(ValueError, match="non-public" if field == "classification" else field):
        sandbox.cli("list")
