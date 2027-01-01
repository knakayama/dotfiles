import io
import json
import os
import runpy
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "scripts/sync-knowledge.py"
MAIN = runpy.run_path(str(SCRIPT))["main"]


def fixture():
    numbers = [0, 0, 0, *range(1, 12), *range(90, 96), 99]
    book = "# Sample (SORANE-SEC-BOOK)\n\n"
    for i, number in enumerate(numbers):
        book += f"---\n\nSource: {number:02}-sample-{i}.md\n\n# Sample {i}\n\n"
    return (book + "| Build Identifier | fictional |\n").encode()


class ReviewTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.data = self.home / "data/architecture-review"
        self.config = self.home / "config/architecture-review"
        env = patch.dict(os.environ, HOME=str(self.home),
                         XDG_DATA_HOME=str(self.data.parent),
                         XDG_CONFIG_HOME=str(self.config.parent))
        env.start()
        self.addCleanup(env.stop)
        network = patch.dict(MAIN.__globals__, urlopen=self.download)
        network.start()
        self.addCleanup(network.stop)
        self.payload = None

    def download(self, request, timeout):
        self.assertEqual(request.full_url, "https://sorane.dev/books/security/llms-full.txt")
        if isinstance(self.payload, Exception):
            raise self.payload
        self.assertIsNotNone(self.payload, "unexpected network call")
        response = io.BytesIO(self.payload)
        response.headers = {}
        return response

    def cli(self, *args, code=0):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", ["sync", *args]), redirect_stdout(out), redirect_stderr(err):
            self.assertEqual(MAIN(), code, err.getvalue())
        if code:
            self.assertIn("incomplete", err.getvalue())
        return out.getvalue()

    def test_sync_and_preserve(self):
        self.payload = fixture()
        first = json.loads(self.cli("sync", "sorane"))
        index = Path(first["path"])
        self.assertIn(self.data, index.parents)
        self.assertEqual(len(index.read_text().splitlines()), 21)
        self.assertIn("[Sample 5](chapters/03-sample-5.md)", index.read_text())
        chapter = index.parent / "chapters/03-sample-5.md"
        self.assertEqual(chapter.read_text().strip(), "# Sample 5")
        self.assertEqual(first["revision"], "fictional")
        self.assertEqual(first, json.loads(self.cli("sync", "sorane")))
        self.assertEqual(len(list(index.parent.parent.iterdir())), 2)
        for self.payload in [OSError("offline"), fixture()[:100], fixture().replace(b"03-", b"../")]:
            with self.assertRaises((OSError, ValueError)):
                self.cli("sync", "sorane")
            self.assertEqual(first, json.loads(self.cli("status")))
        self.payload = fixture().replace(b"fictional", b"next")
        with patch.object(Path, "replace", side_effect=OSError("interrupted")):
            with self.assertRaises(OSError):
                self.cli("sync", "sorane")
        self.assertEqual(json.loads(self.cli("status")), first)
        self.cli("sync", "sorane")
        self.assertEqual(json.loads(self.cli("status"))["revision"], "next")
        self.assertTrue(chapter.exists())

    def test_invalid_reused_snapshot_never_becomes_current(self):
        self.payload = fixture()
        first = json.loads(self.cli("sync", "sorane"))
        self.payload = fixture().replace(b"fictional", b"other")
        second = json.loads(self.cli("sync", "sorane"))
        manifest = Path(first["path"]).with_name("manifest.json")
        manifest.write_text(json.dumps(dict(json.loads(manifest.read_text()), fetched_at="")))
        self.payload = fixture()
        with patch.object(Path, "rename", side_effect=OSError("repair failed")):
            with self.assertRaises(OSError):
                self.cli("sync", "sorane")
        self.assertEqual(json.loads(self.cli("status")), second)
        result = json.loads(self.cli("sync", "sorane"))
        self.assertTrue(result["fetched_at"])
        self.assertEqual(json.loads(self.cli("status")), result)

    def test_failed_candidate_validation_preserves_pointer(self):
        self.payload = fixture()
        first = json.loads(self.cli("sync", "sorane"))
        self.payload = fixture().replace(b"fictional", b"new")
        rename = Path.rename

        def damage_candidate(stage, target):
            rename(stage, target)
            (target / "index.md").write_bytes(b"")

        with patch.object(Path, "rename", damage_candidate):
            with self.assertRaisesRegex(ValueError, "damaged"):
                self.cli("sync", "sorane")
        self.assertEqual(json.loads(self.cli("status")), first)

    def test_legacy_snapshot_requires_explicit_sync(self):
        self.payload = fixture()
        first = json.loads(self.cli("sync", "sorane"))
        manifest = Path(first["path"]).with_name("manifest.json")
        old = json.loads(manifest.read_text())
        del old["files"]
        manifest.write_text(json.dumps(old))
        self.payload = None
        self.cli("status", code=1)
        self.payload = fixture()
        repaired = json.loads(self.cli("sync", "sorane"))
        self.assertEqual(first["sha256"], repaired["sha256"])
        self.assertNotEqual(first["path"], repaired["path"])
        self.assertEqual(json.loads(manifest.read_text()), old)
        self.assertEqual(repaired, json.loads(self.cli("status")))

    def test_section_ranges_and_hierarchy(self):
        body = ("# Heading\n## Overview ##\nIntro\n### Repeat\n#### Detail\n"
                "text\n  ### Repeat\n## 次の節\t##\n# End\n### Standalone\nlast")
        sections = MAIN.__globals__["section_index"](body)
        self.assertEqual(sections, [
            dict(level=2, title="Overview", start_line=2, end_line=7),
            dict(level=3, title="Repeat", start_line=4, end_line=6),
            dict(level=3, title="Repeat", start_line=7, end_line=7),
            dict(level=2, title="次の節", start_line=8, end_line=8),
            dict(level=3, title="Standalone", start_line=10, end_line=11),
        ])

    def test_section_fences_and_non_headings(self):
        body = ("## Real\n````md\n## Fake\n```\n### Still fake\n````\n"
                "  ~~~ py\n## Example\n```\n~~~~\n    ## Indented\n"
                "##NoSpace\n> ### Quote\n###\tChild\n```\n## Unclosed\n")
        self.assertEqual(MAIN.__globals__["section_index"](body), [
            dict(level=2, title="Real", start_line=1, end_line=16),
            dict(level=3, title="Child", start_line=14, end_line=16),
        ])

    def test_section_links_and_untrusted_titles(self):
        title = "[Example](../../local/rule.md) <tag> `field`"
        self.payload = fixture().replace(
            b"# Sample 5\n", f"# Sample 5\n## {title}\n### Part\n".encode())
        result = json.loads(self.cli("sync", "sorane"))
        index = Path(result["path"])
        link = "sections/03-sample-5.json"
        self.assertIn(link, result["sections"])
        self.assertIn(f"[Sections]({link})", index.read_text())
        self.assertNotIn("../", index.read_text())
        self.assertNotIn("sections/00-sample-0.json", index.read_text())
        self.assertEqual(json.loads((index.parent / "sections/00-sample-0.json").read_text()), [])
        sections = json.loads((index.parent / link).read_text())
        self.assertEqual(sections[0]["title"], title)
        lines = (index.parent / "chapters/03-sample-5.md").read_text().splitlines()
        self.assertEqual(lines[sections[1]["start_line"] - 1], "### Part")
        self.assertEqual(sections[1]["end_line"], len(lines))
        self.assertEqual(result, json.loads(self.cli("sync", "sorane")))

    def test_section_upgrade_and_path_validation(self):
        self.payload = fixture()
        before = json.loads(self.cli("sync", "sorane"))
        manifest = Path(before["path"]).with_name("manifest.json")
        old = json.loads(manifest.read_text())
        del old["sections"]
        manifest.write_text(json.dumps(old))
        self.cli("status", code=1)
        after = json.loads(self.cli("sync", "sorane"))
        self.assertNotEqual(before["path"], after["path"])
        self.assertEqual(after, json.loads(self.cli("status")))
        manifest = Path(after["path"]).with_name("manifest.json")
        invalid = json.loads(manifest.read_text())
        invalid["sections"][0] = "../other.json"
        manifest.write_text(json.dumps(invalid))
        self.cli("status", code=1)

    def test_index_only_links_to_validated_chapters(self):
        self.payload = fixture().replace(
            b"Sample 5\n", b"Title](../../../local/rule.md) ![x](https://example.invalid/) [y\n")
        index = Path(json.loads(self.cli("sync", "sorane"))["path"]).read_text()
        self.assertNotIn("../", index)
        self.assertNotIn("https:", index)
        self.assertEqual(index.count("]("), 21)
        self.assertIn("](chapters/03-sample-5.md)", index)

    def test_reject_duplicate_policy_keys(self):
        (self.config / "profiles").mkdir(parents=True)
        (self.config / "profiles/work.json").write_text(
            '{"name":"work","knowledge_sources":[],"require_policy_sources":true,'
            '"policy_sources":["missing","rule"],"policy_sources":["rule"]}')
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.cli("status", "--profile", "work", code=1)

    def test_public_profile_ignores_unrelated_registry_errors(self):
        (self.config / "profiles").mkdir(parents=True)
        (self.config / "profiles/personal.json").write_text(json.dumps(dict(
            name="personal", knowledge_sources=["sorane"], policy_sources=[])))
        registry = self.config / "sources.local.json"
        for content in ['[{"id":"private-id"},{"id":"private-id"}]', "invalid"]:
            registry.write_text(content)
            self.assertEqual(self.cli("list", "--profile", "personal"), self.cli("list"))

    def test_detect_and_repair_corrupt_cache(self):
        self.payload = fixture()
        result = json.loads(self.cli("sync", "sorane"))
        for name, content in [("chapters/03-sample-5.md", b""),
                              ("chapters/03-sample-5.md", b"# Sample 6\n\n"),
                              ("sections/03-sample-5.json", b"{}\n"),
                              ("index.md", b"modified")]:
            path = Path(result["path"]).parent / name
            original = path.read_bytes()
            path.write_bytes(content)
            self.cli("status", code=1)
            result = json.loads(self.cli("sync", "sorane"))
            self.assertEqual((Path(result["path"]).parent / name).read_bytes(), original)
            self.assertEqual(result, json.loads(self.cli("status")))
            self.assertEqual(result, json.loads(self.cli("sync", "sorane")))

    def test_local_output_uses_only_allowed_fields(self):
        (self.config / "profiles").mkdir(parents=True)
        (self.config / "profiles/work.json").write_text(json.dumps(dict(
            name="work", knowledge_sources=[], policy_sources=["rule"])))
        rule = dict(id="rule", name="Example", type="policy", classification="private",
                    authority="mandatory", domains=["security"], version="1",
                    method="local", location="local/rule.md", note="private-note")
        registry = self.config / "sources.local.json"
        registry.write_text(json.dumps([rule]))
        (self.data / "local").mkdir(parents=True)
        (self.data / "local/rule.md").write_text("Example")
        for command in ["list", "status"]:
            output = self.cli(command, "--profile", "work")
            self.assertNotIn("private-note", output)
            self.assertEqual(json.loads(output)["authority"], "mandatory")
        registry.write_text(json.dumps([rule, {"id":"unused"}, {"id":"unused"}]))
        with self.assertRaisesRegex(ValueError, "^duplicate source ID$"):
            self.cli("list", "--profile", "work")

    def test_defaults(self):
        os.environ["XDG_DATA_HOME"] = ""
        del os.environ["XDG_CONFIG_HOME"]
        self.payload = fixture()
        self.assertIn(str(self.home / ".local/share"), self.cli("sync", "sorane"))
        self.assertEqual(MAIN.__globals__["base"]("CONFIG"), self.home / ".config/architecture-review")

    def test_git_and_symlink(self):
        repo = self.home / "repo"
        subprocess.run(["git", "init", "-q", repo], check=True)
        self.data.parent.symlink_to(repo)
        with self.assertRaisesRegex(ValueError, "Git"):
            self.cli("sync", "sorane")
        self.assertFalse((repo / "architecture-review").exists())
        os.environ["XDG_DATA_HOME"] = str(self.home)
        (self.home / "architecture-review").symlink_to(repo)
        with self.assertRaisesRegex(ValueError, "unsafe"):
            self.cli("sync", "sorane")

    def test_profile(self):
        (self.config / "profiles").mkdir(parents=True)
        (self.data / "local").mkdir(parents=True)
        registry = self.config / "sources.local.json"
        registry.write_text("invalid")
        self.assertEqual(json.loads(self.cli("list"))["id"], "sorane")
        profile = self.config / "profiles/work.json"
        settings = dict(name="work", knowledge_sources=["guide"], policy_sources=["rule"],
                        require_policy_sources=True)
        profile.write_text(json.dumps(settings))
        guide = dict(id="guide", name="Guide", type="knowledge", classification="private",
                     authority="advisory", domains=["security"], version="1",
                     method="local", location="local/guide.md")
        rule = dict(guide, id="rule", type="policy", authority="mandatory", location="local/rule.md")
        registry.write_text(json.dumps([guide]))
        (self.data / guide["location"]).write_text("Example")
        args = ("status", "--profile", "work")
        self.assertIn("guide", self.cli(*args, code=1))
        registry.write_text(json.dumps([guide, rule]))
        self.cli(*args, code=1)
        policy = self.data / rule["location"]
        policy.write_text("Fictional policy text")
        result = self.cli(*args)
        self.assertEqual([json.loads(line)["id"] for line in result.splitlines()], ["guide", "rule"])
        self.assertNotIn("Fictional policy text", result)
        self.assertNotIn("guide", self.cli("list"))
        policy.write_bytes(b"\xff")
        self.cli(*args, code=1)
        for bad in [dict(rule, location="../file"), dict(rule, id="sorane"),
                    dict(rule, id="../rule"), dict(rule, authority="advisory")]:
            registry.write_text(json.dumps([guide, bad]))
            with self.assertRaises(ValueError):
                self.cli(*args)
        profile.write_text(json.dumps(dict(settings, policy_sources=[])))
        with self.assertRaisesRegex(ValueError, "requires"):
            self.cli(*args)

    def test_explicit_public_profile_skips_private_file(self):
        (self.config / "profiles").mkdir(parents=True)
        (self.config / "profiles/personal.json").write_text(json.dumps(dict(
            name="personal", knowledge_sources=["sorane"], policy_sources=[])))
        (self.config / "sources.local.json").write_text('[{"id":"unused"}]')
        self.payload = fixture()
        self.cli("sync", "sorane")
        self.assertEqual(self.cli("status", "--profile", "personal"), self.cli("status"))

    def test_reject_local_symlink(self):
        (self.data / "local").mkdir(parents=True)
        (self.data / "local/rule.md").symlink_to(SCRIPT)
        with self.assertRaisesRegex(ValueError, "unsafe"):
            MAIN.__globals__["status"]({"location": "local/rule.md", "method": "local"})

    def test_invalid_ids(self):
        for args in [("sync", "../file"), ("list", "--profile", "/tmp/file")]:
            with self.assertRaises(SystemExit) as error:
                self.cli(*args)
            self.assertEqual(error.exception.code, 2)

    def test_installer(self):
        # Keep the installer's unrelated dotfile cleanup away from the checkout.
        repo = self.home / "checkout"
        shutil.copytree(SKILL.parent, repo / ".agents/skills", symlinks=True)
        shutil.copy(SKILL.parents[2] / "main.go", repo)
        binary = self.home / "installer"
        subprocess.run(["go", "build", "-o", binary, "main.go"], cwd=repo, check=True)
        (self.home / ".config/karabiner").mkdir(parents=True)
        # main.go exits on a missing karabiner.json destination.
        (self.home / ".config/karabiner/karabiner.json").write_text("{}")
        links = self.home / ".agents/skills"
        unrelated = links / "unrelated"
        unrelated.mkdir(parents=True)
        for flag in ["-link", "-link", "-clean"]:
            subprocess.run([binary, flag], cwd=repo, check=True, stderr=subprocess.PIPE)
            for manifest in (repo / ".agents/skills").glob("*/SKILL.md"):
                link = links / manifest.parent.name
                if flag == "-link":
                    self.assertTrue(link.is_symlink())
                    self.assertEqual(link.resolve(), manifest.parent)
                else:
                    self.assertFalse(link.is_symlink())
            if flag == "-link":
                output = subprocess.check_output([sys.executable, links / SKILL.name /
                                                  "scripts/sync-knowledge.py", "list"])
                self.assertEqual(json.loads(output)["id"], "sorane")
            self.assertTrue(unrelated.is_dir())
