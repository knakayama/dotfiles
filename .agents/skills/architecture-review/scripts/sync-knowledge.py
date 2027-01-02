"""Manage public snapshots and resolve explicitly selected local references."""

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from collections.abc import Iterable
from datetime import UTC, datetime
from http.client import HTTPException
from pathlib import Path
from typing import Literal, NotRequired, TypedDict, TypeGuard
from urllib.request import Request, urlopen
from uuid import uuid4

SORANE_SECTIONS = [0, 0, 0, *range(1, 12), *range(90, 96), 99]
REGISTRY = Path(__file__).resolve().parents[1] / "references/sources.json"


class Source(TypedDict):
    id: str
    name: str
    domains: list[str]
    type: str
    classification: str
    authority: str
    version: str
    method: str
    location: str
    url: NotRequired[str]


class FileRecord(TypedDict):
    size: int
    sha256: str


type Metadata = dict[str, object]


def identifier(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value):
        raise ValueError("invalid source or profile ID")
    return value


def external(path: Path) -> Path:
    for parent in (path, *path.parents):
        marker = parent / ".git"
        if marker.is_file() or (marker / "HEAD").exists() or parent.name == ".git":
            raise ValueError(f"refusing Git storage at {parent}")
    return path


def base(kind: Literal["CONFIG", "DATA"]) -> Path:
    default = ".config" if kind == "CONFIG" else ".local/share"
    root = Path(os.getenv(f"XDG_{kind}_HOME") or Path.home() / default)
    if not root.is_absolute():
        raise ValueError("XDG paths must be absolute")
    return child(root.resolve(), "architecture-review")


def child(root: Path, relative: str) -> Path:
    path = root / relative
    if root not in path.parents or path.resolve() != path or path.is_symlink():
        raise ValueError(f"unsafe path: {path}")
    return external(path)


def read_json(path: Path) -> object:
    def unique_keys(pairs: list[tuple[str, object]]) -> Metadata:
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("duplicate JSON key")
        return obj

    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_keys)


def digest(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def valid_chapters(names: object) -> TypeGuard[list[str]]:
    return (
        isinstance(names, list)
        and len(set(names)) == len(SORANE_SECTIONS)
        and all(re.fullmatch(r"[0-9]{2}-[a-z0-9-]+\.md", n) for n in names)
        and [int(n[:2]) for n in names] == SORANE_SECTIONS
    )


def split_book(raw: bytes) -> tuple[dict[str, str], str]:
    text = raw.decode("utf-8").replace("\r\n", "\n")
    parts: list[str] = re.split(r"^---\n\nSource: ([^\n]+)\n\n", text, flags=re.M)
    names = parts[1::2]
    if (
        "SORANE-SEC-BOOK" not in parts[0]
        or not valid_chapters(names)
        or text.count("\nSource: ") != len(names)
    ):
        raise ValueError("unexpected Sorane document structure")
    chapters = dict(zip(names, parts[2::2], strict=True))
    build = re.search(r"^\| Build Identifier \| ([^|\n]+) \|$", parts[-1], re.M)
    if not build or any(not body.strip() for body in chapters.values()):
        raise ValueError("incomplete book or missing build identifier")
    revision: str = build.group(1)
    return chapters, revision


class Section(TypedDict):
    level: int
    title: str
    start_line: int
    end_line: int


def section_index(body: str) -> list[Section]:
    """Index ATX sections by inclusive line range, skipping fenced examples."""
    sections: list[Section] = []
    pending: list[Section] = []
    fence = None
    lines = body.split("\n")
    if lines[-1] == "":
        lines.pop()
    for number, line in enumerate(lines, 1):
        if fence:
            if fence.fullmatch(line):
                fence = None
            continue
        opening = re.match(r" {0,3}(`{3,}|~{3,})(.*)", line)
        if opening:
            marker, info = opening.groups()
            if marker[0] == "~" or "`" not in info:
                # A closing fence must use the same character at least as many times.
                fence = re.compile(r" {0,3}" + marker + marker[0] + r"*[ \t]*")
            continue
        heading = re.fullmatch(r" {0,3}(#{1,3})([ \t].*)?", line)
        if not heading:
            continue
        level = len(heading[1])
        while pending and pending[-1]["level"] >= level:
            pending.pop()["end_line"] = number - 1
        title = re.sub(r"[ \t]+#+[ \t]*$", "", heading[2] or "").strip()
        if level > 1 and title:
            entry = Section(level=level, title=title, start_line=number, end_line=len(lines))
            sections.append(entry)
            pending.append(entry)
    return sections


def section_path(name: str) -> str:
    return "sections/" + name[:-3] + ".json"


def file_record(raw: bytes) -> FileRecord:
    return {"size": len(raw), "sha256": digest(raw)}


def verify_snapshot(
    folder: Path, source: Source, key: str, expected: Metadata | None = None
) -> Metadata:
    manifest = read_json(child(folder, "manifest.json"))
    if not isinstance(manifest, dict) or any(manifest.get(k) != v for k, v in source.items()):
        raise ValueError("snapshot source mismatch")
    names = manifest["chapters"]
    if (
        manifest["sha256"] != key
        or not manifest["revision"]
        or not manifest["fetched_at"]
        or not valid_chapters(names)
    ):
        raise ValueError("invalid snapshot")
    datetime.fromisoformat(manifest["fetched_at"])
    if expected and manifest != dict(expected, fetched_at=manifest["fetched_at"]):
        raise ValueError("snapshot differs from download")
    if "files" not in manifest or "sections" not in manifest:
        raise ValueError("legacy snapshot, run sync sorane")
    sections = [section_path(name) for name in names]
    if manifest["sections"] != sections:
        raise ValueError("invalid section index paths")
    for relative in ["index.md", *sections, *("chapters/" + name for name in names)]:
        path = child(folder, relative)
        record = manifest["files"][relative]
        if (
            not path.is_file()
            or not record["size"]
            or path.stat().st_size != record["size"]
            or file_record(path.read_bytes()) != record
        ):
            raise ValueError(f"damaged {relative}, run sync sorane")
    return dict(
        source,
        path=str(folder / "index.md"),
        chapters=names,
        sha256=key,
        sections=sections,
        revision=manifest["revision"],
        fetched_at=manifest["fetched_at"],
    )


def current_folder(root: Path) -> Path:
    name = child(root, "current").read_text(encoding="ascii").strip()
    if not re.fullmatch("[0-9a-f]{64}(-[0-9a-f]{32})?", name):
        raise ValueError("invalid snapshot ID")
    return child(root, name)


def snapshot(root: Path, source: Source) -> Metadata:
    folder = current_folder(root)
    return verify_snapshot(folder, source, folder.name[:64])


def prepare_snapshot(
    root: Path, stage: Path, source: Source, manifest: Metadata
) -> tuple[Path, Metadata]:
    key = manifest["sha256"]
    if not isinstance(key, str):
        raise ValueError("invalid snapshot digest")
    target = child(root, key)
    try:
        active = current_folder(root)
        if active.name[:64] == key:
            target = active
    except FileNotFoundError, ValueError:
        pass  # First sync or an invalid pointer. Never write through the pointer.
    if target.exists():
        try:
            return target, verify_snapshot(target, source, key, manifest)
        except OSError, ValueError, KeyError, TypeError:
            # Preserve the old directory, including any readers still using it.
            target = child(root, f"{key}-{uuid4().hex}")
    stage.rename(target)
    return target, verify_snapshot(target, source, key, manifest)


def fetch_book(source: Source) -> bytes:
    if "url" not in source:
        raise ValueError("missing public source URL")
    request = Request(source["url"], headers={"User-Agent": "architecture-review/1.0"})
    with urlopen(request, timeout=30) as response:
        raw = response.read(8 * 1024 * 1024)
        if not isinstance(raw, bytes):
            raise ValueError("expected a binary response")
        if response.read(1) or len(raw) != int(response.headers.get("Content-Length", len(raw))):
            raise ValueError("oversized or truncated response")
    return raw


def write_snapshot(
    stage: Path, source: Source, chapters: dict[str, str], revision: str, checksum: str
) -> Metadata:
    (stage / "chapters").mkdir(parents=True)
    (stage / "sections").mkdir()
    index = []
    files = {}
    for name, body in chapters.items():
        relative = "chapters/" + name
        data = body.encode("utf-8")
        (stage / relative).write_bytes(data)
        files[relative] = file_record(data)
        sections = section_index(body)
        section_file = section_path(name)
        data = (json.dumps(sections, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        (stage / section_file).write_bytes(data)
        files[section_file] = file_record(data)
        # Keep Markdown syntax out of labels, including links and raw HTML.
        heading = re.search(r"^# ([A-Za-z0-9 ,.&:()'-]+)$", body, re.M)
        link = f" [Sections]({section_file})" if sections else ""
        index.append(f"- [{heading[1] if heading else name}]({relative}){link}\n")
    data = "".join(index).encode("utf-8")
    (stage / "index.md").write_bytes(data)
    files["index.md"] = file_record(data)
    manifest: Metadata = dict(
        source,
        revision=revision,
        sha256=checksum,
        chapters=list(chapters),
        sections=[section_path(name) for name in chapters],
        files=files,
        fetched_at=datetime.now(UTC).isoformat(),
    )
    (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def sync(source: Source) -> Metadata:
    root = child(base("DATA"), source["location"])
    raw = fetch_book(source)
    chapters, revision = split_book(raw)
    current = child(root, "current")
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp) / "book"
        manifest = write_snapshot(stage, source, chapters, revision, digest(raw))
        target, result = prepare_snapshot(root, stage, source, manifest)
        pointer = Path(tmp) / "current"
        pointer.write_text(target.name + "\n", encoding="ascii")
        pointer.replace(current)
    return result


def registry(path: Path) -> list[Metadata]:
    entries = read_json(path)
    if not isinstance(entries, list):
        raise ValueError("source registry must be an array of objects")
    result: list[Metadata] = []
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("source registry entries must be objects")
        result.append(entry)
    return result


def source_metadata(item: Metadata, *, public: bool) -> Source:
    key = identifier(item["id"])

    def field(name: str) -> str:
        value = item[name]
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"invalid {name} for source: {key}")
        return value

    domains = item["domains"]
    if (
        not isinstance(domains, list)
        or not domains
        or not all(isinstance(domain, str) and domain.strip() for domain in domains)
    ):
        raise ValueError(f"invalid domains for source: {key}")
    source = Source(
        id=key,
        name=field("name"),
        domains=domains,
        type=field("type"),
        authority=field("authority"),
        classification=field("classification"),
        version=field("version"),
        method=field("method"),
        location=field("location"),
    )
    if public:
        if source["classification"] != "public":
            raise ValueError("non-public entry in public registry")
        source["url"] = field("url")
    elif (
        source["method"] != "local"
        or source["location"] != f"local/{key}.md"
        or source["classification"] != "private"
    ):
        raise ValueError(f"invalid local source: {key}")
    return source


def read_profile_requirements(config: Path, profile: str) -> dict[str, tuple[str, str]]:
    settings = read_json(child(config, f"profiles/{identifier(profile)}.json"))
    if not isinstance(settings, dict) or settings["name"] != profile:
        raise ValueError("profile name mismatch")
    required = settings.get("require_policy_sources", False)
    if not isinstance(required, bool) or (required and not settings["policy_sources"]):
        raise ValueError("profile requires policy sources")
    requested: dict[str, tuple[str, str]] = {}
    for kind, authority in [("knowledge", "advisory"), ("policy", "mandatory")]:
        ids = settings[kind + "_sources"]
        if not isinstance(ids, list):
            raise ValueError("profile selections must be arrays")
        for value in ids:
            key = identifier(value)
            if key in requested:
                raise ValueError("duplicate profile selection")
            requested[key] = (kind, authority)
    if not requested:
        raise ValueError("empty profile")
    return requested


def load_private_sources(config: Path, public: dict[str, Source]) -> dict[str, Metadata]:
    private: dict[str, Metadata] = {}
    local = child(config, "sources.local.json")
    entries = registry(local) if local.exists() else []
    for entry in entries:
        key = identifier(entry["id"])
        if key in public or key in private:
            raise ValueError("duplicate source ID")
        private[key] = entry
    return private


def selection(profile: str | None, public: list[Source]) -> Iterable[tuple[str, Source | None]]:
    sources = {item["id"]: item for item in public}
    if len(sources) != len(public):
        raise ValueError("duplicate public source ID")
    if not profile:
        return [(item["id"], item) for item in public]
    config = base("CONFIG")
    requested = read_profile_requirements(config, profile)
    private = load_private_sources(config, sources) if requested.keys() - sources.keys() else {}
    selected: dict[str, Source | None] = {}
    for key, expected in requested.items():
        item = sources.get(key)
        if key in private:
            item = source_metadata(private[key], public=False)
        if item is not None and (item["type"], item["authority"]) != expected:
            raise ValueError(f"wrong source type or authority: {key}")
        selected[key] = item
    return selected.items()


def status(item: Source) -> Metadata:
    path = child(base("DATA"), item["location"])
    if item["method"] == "sorane-text":
        return snapshot(path, item)
    if not path.is_file():
        raise ValueError("missing local file")
    raw = path.read_bytes()
    if not raw.decode("utf-8").strip():
        raise ValueError("empty local file")
    return dict(item, path=str(path), sha256=digest(raw))


ERRORS = (OSError, HTTPException, ValueError, KeyError, TypeError, RuntimeError)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("sync").add_argument("id", type=identifier)
    for command in ["list", "status"]:
        commands.add_parser(command).add_argument("--profile", type=identifier)
    args = parser.parse_args()
    public = [source_metadata(entry, public=True) for entry in registry(REGISTRY)]
    if args.command == "sync":
        source = next((s for s in public if s["id"] == args.id), None)
        if not source or source["method"] != "sorane-text":
            raise ValueError("only sorane supports sync")
        print(json.dumps(sync(source), indent=2))
        return 0
    failed = False
    for key, item in selection(args.profile, public):
        try:
            if item is None:
                raise ValueError("unregistered source")
            print(json.dumps(item if args.command == "list" else status(item)))
        except ERRORS as error:
            print(f"incomplete: {key}: {error}", file=sys.stderr)
            failed = True
    return int(failed)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ERRORS as error:
        sys.exit(f"incomplete: {error}")
