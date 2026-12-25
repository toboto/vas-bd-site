"""Git history checks on throwaway repositories. No network or real media."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audio_policy as policy


def track(key="demo", version=1, digest="1"):
    return {
        "id": key, "title": "Example", "category": "Test", "description": "Fixture",
        "src": "/audio/{}-v{}.mp3".format(key, version), "duration": 2,
        "waveform": [0.5] * 64, "version": version, "sha256": digest * 64,
    }


def git(*args):
    return subprocess.check_output(["git", *args]).decode().strip()


class GitPolicyTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.tmp.name)
        self.addCleanup(self.enter_isolated_env())
        git("init", "-q", "-b", "main")
        self.file = Path(policy.MANIFEST)
        self.file.parent.mkdir(parents=True)
        self.save(track())
        self.base = self.commit()

    def enter_isolated_env(self):
        # Neither consume an outer repo's index nor run its configured hooks.
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_AUTHOR_NAME="Test", GIT_AUTHOR_EMAIL="test@example.invalid",
                   GIT_COMMITTER_NAME="Test", GIT_COMMITTER_EMAIL="test@example.invalid")
        scoped = patch.dict(os.environ, env, clear=True)
        scoped.start()
        return scoped.stop

    def save(self, *tracks):
        self.file.write_text(json.dumps(tracks), encoding="utf-8")

    def commit(self):
        git("add", "-A", "-f", ".")
        git("commit", "-qm", "test")
        return git("rev-parse", "HEAD")

    def test_final_only_and_missing_base(self):
        self.save(track(version=2, digest="2"))
        head = self.commit()
        policy.Scan().check(head)
        policy.Scan().check(head, self.base)
        for base in ("", "HEAD", "a" * 40):
            with self.assertRaises(ValueError):
                policy.Scan().check(head, base)
        git("clone", "-q", "--no-local", "--depth=1", ".", "shallow")
        os.chdir("shallow")
        with self.assertRaisesRegex(ValueError, "Full history"):
            policy.Scan().check(head, head)

    def test_deleted_before_merge_and_hook_multiple_refs(self):
        git("switch", "-qc", "side")
        media = Path("accidental.Mp3")
        media.write_text("placeholder")
        self.commit()
        media.unlink()
        Path("other.md").write_text("clean result")
        self.commit()
        git("switch", "-q", "main")
        Path("readme.md").write_text("ok")
        clean = self.commit()
        git("merge", "-q", "--no-ff", "-m", "merge", "side")
        head = git("rev-parse", "HEAD")
        policy.Scan().check(head)
        with self.assertRaisesRegex(ValueError, "extension"):
            policy.Scan().check(head, self.base)
        with patch.object(policy, "TRUSTED_BASE", self.base):
            refs = ["main {} main {}\n".format(clean, self.base),
                    "(delete) {} old {}\n".format(policy.ZERO, self.base),
                    "side {} side {}\n".format(head, policy.ZERO)]
            with self.assertRaisesRegex(ValueError, "extension"):
                policy.check_push(refs)

    def test_renamed_blob_and_symlink(self):
        Path("normal").write_text("unchanged text")
        self.commit()
        Path("normal").rename("recording.WAV.txt")
        with self.assertRaisesRegex(ValueError, "extension"):
            policy.Scan().check(self.commit(), self.base)
        Path("recording.WAV.txt").unlink()
        Path("link").symlink_to(self.file)
        with self.assertRaisesRegex(ValueError, "Symlink"):
            policy.Scan().check(self.commit())

    def test_forbidden_content_and_paths(self):
        cases = [
            ("public/AUDIO/input.txt", b"test"),
            ("docs/archive.7z", b"test"),
            ("public/product-introduction.pdf", b"unapproved"),
            ("readme.md", b"ID3fake"),
            ("binary.txt", b"bad\x00text"),
            ("random.bin", bytes([255])),
            ("sounds.txt", b"version https://git-lfs.github.com/spec/v1\n"),
            ("data.json", b'data:' + b'audio/mpeg;base64,AAAA'),
            ("wrapped.txt", (b"x" * 76 + b"\n") * 17),
            (".gitattributes", b"*.file filter=" + b"lfs"),
            ("movie.txt", b"1234ftyp"),
            ("nested.txt", b"PK\x03\x04"),
            ("huge.txt", b"x" * (policy.MAX_FILE + 1)),
        ]
        for name, payload in cases:
            with self.subTest(name=name):
                path = Path(name)
                path.parent.mkdir(exist_ok=True, parents=True)
                path.write_bytes(payload)
                with self.assertRaises(ValueError):
                    policy.Scan().check(self.commit())
                path.unlink()

    def test_submodules_and_non_commit_refs(self):
        git("update-index", "--add", "--cacheinfo", "160000," + self.base + ",external")
        git("commit", "-qm", "gitlink")
        with self.assertRaisesRegex(ValueError, "non-file"):
            policy.Scan().check(git("rev-parse", "HEAD"))
        blob = git("rev-parse", self.base + ":" + policy.MANIFEST)
        with self.assertRaisesRegex(ValueError, "full commit"):
            policy.Scan().check(blob)

    def test_different_script_and_proposal_directories(self):
        Path("release.py").write_text("raise RuntimeError('must not be imported')")
        script = str(Path(policy.__file__).resolve())
        subprocess.run([sys.executable, "-I", "-B", script,
                        "--base", self.base, "--head", self.commit()], check=True)

    def test_manifest_identity(self):
        self.save(track(), track())
        with self.assertRaises(ValueError):
            policy.Scan().check(self.commit())
        git("switch", "-qc", "same-version", self.base)
        self.save(track(digest="2"))
        with self.assertRaisesRegex(ValueError, "reused"):
            policy.Scan().check(self.commit(), self.base)
        self.file.unlink()
        with self.assertRaisesRegex(ValueError, "Missing"):
            policy.Scan().check(self.commit())

    def test_removed_version_cannot_be_recycled(self):
        self.save(track(version=2, digest="2"))
        self.commit()
        self.save(track(key="other"))
        removed = self.commit()
        self.save(track(version=2, digest="3"))
        with self.assertRaisesRegex(ValueError, "reused"):
            policy.Scan().check(self.commit(), removed)
        git("switch", "-qc", "revert-version", removed)
        self.save(track())
        with self.assertRaisesRegex(ValueError, "decreased"):
            policy.Scan().check(self.commit(), removed)


if __name__ == "__main__":
    unittest.main()
