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
