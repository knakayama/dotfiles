"""Manage public snapshots and resolve explicitly selected local references."""

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from http.client import HTTPException
from pathlib import Path
from urllib.request import Request, urlopen

SORANE_SECTIONS = [0, 0, 0, *range(1, 12), *range(90, 96), 99]
REGISTRY = Path(__file__).resolve().parents[1] / "references/sources.json"


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value):
        raise ValueError("invalid source or profile ID")
    return value


def external(path):
    for parent in (path, *path.parents):
        marker = parent / ".git"
        if marker.is_file() or (marker / "HEAD").exists() or parent.name == ".git":
            raise ValueError(f"refusing Git storage at {parent}")
    return path


def base(kind):
    default = ".config" if kind == "CONFIG" else ".local/share"
    root = Path(os.getenv(f"XDG_{kind}_HOME") or Path.home() / default)
    if not root.is_absolute():
        raise ValueError("XDG paths must be absolute")
    return child(root.resolve(), "architecture-review")


def child(root, relative):
    path = root / relative
    if root not in path.parents or path.resolve() != path or path.is_symlink():
        raise ValueError(f"unsafe path: {path}")
    return external(path)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def split_book(raw):
    text = raw.decode("utf-8").replace("\r\n", "\n")
    parts = re.split(r"^---\n\nSource: ([^\n]+)\n\n", text, flags=re.M)
    names = parts[1::2]
    if ("SORANE-SEC-BOOK" not in parts[0] or len(set(names)) != len(SORANE_SECTIONS)
            or any(not re.fullmatch(r"[0-9]{2}-[a-z0-9-]+\.md", n) for n in names)
            or [int(n[:2]) for n in names] != SORANE_SECTIONS
            or text.count("\nSource: ") != len(names)):
        raise ValueError("unexpected Sorane document structure")
    chapters = dict(zip(names, parts[2::2]))
    build = re.search(r"^\| Build Identifier \| ([^|\n]+) \|$", parts[-1], re.M)
    if not build or any(not body.strip() for body in chapters.values()):
        raise ValueError("incomplete book or missing build identifier")
    return chapters, build[1]


def snapshot(root, source):
    current = child(root, "current")
    key = current.read_text(encoding="ascii").strip()
    if not re.fullmatch("[0-9a-f]{64}", key):
        raise ValueError("invalid snapshot ID")
    folder = child(root, key)
    manifest = read_json(child(folder, "manifest.json"))
    if any(manifest[k] != source[k] for k in ("id", "type", "authority", "url", "domains")):
        raise ValueError("snapshot source mismatch")
    if (manifest["sha256"] != key or not child(folder, "index.md").is_file()
            or not manifest["revision"] or not manifest["fetched_at"]
            or len(set(manifest["chapters"])) != len(SORANE_SECTIONS)):
        raise ValueError("invalid snapshot")
    for name in manifest["chapters"]:
        if not re.fullmatch(r"[0-9]{2}-[a-z0-9-]+\.md", name):
            raise ValueError("invalid chapter filename")
        if not child(folder, "chapters/" + name).is_file():
            raise ValueError("missing chapter")
    return {**manifest, "path": str(folder / "index.md")}


def sync(source):
    root = child(base("DATA"), source["location"])
    request = Request(source["url"], headers={"User-Agent": "architecture-review/1.0"})
    with urlopen(request, timeout=30) as response:
        raw = response.read(8 * 1024 * 1024)
        if response.read(1) or len(raw) != int(response.headers.get("Content-Length", len(raw))):
            raise ValueError("oversized or truncated response")
    chapters, revision = split_book(raw)
    key = digest(raw)
    target = child(root, key)
    current = child(root, "current")
    root.mkdir(parents=True, exist_ok=True)
    # Publish only after the complete immutable snapshot is in place.
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        stage = Path(tmp) / "book"
        (stage / "chapters").mkdir(parents=True)
        index = []
        for name, body in chapters.items():
            (stage / "chapters" / name).write_text(body, encoding="utf-8")
            heading = re.search(r"^# (.+)$", body, re.M)
            index.append(f"- [{heading[1] if heading else name}](chapters/{name})\n")
        manifest = dict(source, revision=revision, sha256=key, chapters=list(chapters),
                        fetched_at=datetime.now(timezone.utc).isoformat())
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        (stage / "index.md").write_text("".join(index), encoding="utf-8")
        if not target.exists():
            stage.rename(target)
        else:
            for file in stage.rglob("*"):
                if file.is_file() and file.name != "manifest.json":
                    if child(target, file.relative_to(stage)).read_bytes() != file.read_bytes():
                        raise ValueError("damaged existing snapshot")
            previous = read_json(child(target, "manifest.json"))
            if previous != dict(manifest, fetched_at=previous["fetched_at"]):
                raise ValueError("inconsistent existing manifest")
        pointer = Path(tmp) / "current"
        pointer.write_text(key + "\n", encoding="ascii")
        pointer.replace(current)
    return snapshot(root, source)


def validate_local(item):
    key = item["id"]
    if (item["method"] != "local" or item["location"] != f"local/{key}.md"
            or item["classification"] != "private"
            or not isinstance(item["domains"], list) or not item["domains"]
            or not item["name"] or not item["version"]):
        raise ValueError(f"invalid local source: {key}")


def selection(profile, public):
    sources = {item["id"]: item for item in public}
    if len(sources) != len(public):
        raise ValueError("duplicate public source ID")
    if not profile:
        return [(item["id"], item) for item in public]
    config = base("CONFIG")
    settings = read_json(child(config, f"profiles/{identifier(profile)}.json"))
    if not isinstance(settings, dict) or settings["name"] != profile:
        raise ValueError("profile name mismatch")
    required = settings.get("require_policy_sources", False)
    if not isinstance(required, bool) or (required and not settings["policy_sources"]):
        raise ValueError("profile requires policy sources")
    local = child(config, "sources.local.json")
    if local.exists():
        entries = read_json(local)
        if not isinstance(entries, list):
            raise ValueError("local registry must be an array")
        for item in entries:
            key = identifier(item["id"])
            if key in sources:
                raise ValueError(f"duplicate source ID: {key}")
            sources[key] = item
    selected = {}
    for kind, authority in [("knowledge", "advisory"), ("policy", "mandatory")]:
        ids = settings[kind + "_sources"]
        if not isinstance(ids, list):
            raise ValueError("profile selections must be arrays")
        for key in ids:
            item = sources.get(identifier(key))
            if item is not None:
                if (item["type"], item["authority"]) != (kind, authority):
                    raise ValueError(f"wrong source type or authority: {key}")
                if item not in public:
                    validate_local(item)
            selected[key] = item
    if not selected:
        raise ValueError("empty profile")
    return selected.items()


def status(item):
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("sync").add_argument("id", type=identifier)
    for command in ["list", "status"]:
        commands.add_parser(command).add_argument("--profile", type=identifier)
    args = parser.parse_args()
    public = read_json(REGISTRY)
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
