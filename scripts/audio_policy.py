"""Inspect Git objects without checking out or executing the proposed changes."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import subprocess
import sys
import unicodedata

# CI may execute a trusted copy of these scripts against another repository.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from release import BINARY_HASHES, check_content, load_json, validate_recordings

MANIFEST = "src/data/recordings.json"
TRUSTED_BASE = "8d688c55ce73b6087881a3b09ebad266a00f2e91"
LEGACY_BLOB = "e8fbdf72bde87b685dbe1c24a90e2b5f685dc59e"
ZERO = "0" * 40
MAX_FILE = 1024 * 1024
ASSETS = {"public/" + key: value for key, value in BINARY_HASHES.items()}
BLOCKED = set("""
    mp3 mp2 mp1 mpa mpg mpeg wav wave aiff aif aifc wma amr awb caf aac ac3 m4a
    m4b m4p m4r flac oga ogg opus spx alac au snd pcm raw mid midi mka ra silk
    webm mp4 m4v m4s mov avi mkv wmv flv ogv 3gp 3gpp 3g2 vob
    zip zipx gz gzip tgz tar bz2 tbz2 xz txz lz lz4 lzma zst 7z rar jar war dmg
    iso cab zstd br ar cpio deb rpm apk pdf webp
""".split())


def git(*args):
    # Never follow local object replacements or fetch missing objects on demand.
    env = dict(os.environ, GIT_NO_REPLACE_OBJECTS="1", GIT_NO_LAZY_FETCH="1",
               GIT_ALLOW_PROTOCOL="", GIT_TERMINAL_PROMPT="0")
    p = subprocess.run(["git", *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env)
    if p.returncode:
        raise ValueError("Git {} failed. Use a complete local clone and fetch both commits.".format(args[0]))
    return p.stdout


def require_commit(sha):
    if not re.fullmatch("[0-9a-f]{40}", sha) or git("cat-file", "-t", sha).strip() != b"commit":
        raise ValueError("Expected a full commit SHA. Tags containing other objects are unsupported.")


def tree(sha, *paths):
    rows = git("ls-tree", "--full-tree", "-rlz", sha, "--", *paths)
    for row in rows.split(b"\0"):
        if not row:
            continue
        meta, raw_path = row.split(b"\t", 1)
        mode, kind, oid, size = meta.decode("ascii").split()
        path = raw_path.decode("utf-8")
        if kind != "blob" or mode not in ("100644", "100755"):
            raise ValueError("Symlink or non-file entry: " + ascii(path))
        if int(size) > MAX_FILE:
            raise ValueError("File larger than 1 MiB: " + ascii(path))
        yield path, oid


def inspect(path, oid, checked):
    # Path checks are repeated even when a rename reuses an already checked blob.
    normalized = unicodedata.normalize("NFKC", path).casefold()
    parts = normalized.split("/")
    if ("\\" in normalized or any(not p or p != p.rstrip(" .") or p == "audio" for p in parts)
            or any(not c.isprintable() for c in normalized)):
        raise ValueError("Forbidden directory or unsafe path")
    if path in ASSETS:
        if (path, oid) not in checked:
            if hashlib.sha256(git("cat-file", "blob", oid)).hexdigest() != ASSETS[path]:
                raise ValueError("Unapproved product asset")
            checked.add((path, oid))
        return
    if any(ext in BLOCKED for part in parts for ext in part.split(".")[1:]):
        raise ValueError("Media, archive or unapproved binary extension")
    if oid in checked:
        return
    data = git("cat-file", "blob", oid)
    if re.search(rb"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", data):
        raise ValueError("Binary control characters")
    if re.search(rb"(?m)^[^\n#]*\bfilter\s*=\s*lfs\b", data):
        raise ValueError("Git LFS filter")
    if re.search(rb"(?m)^(?:[A-Za-z0-9+/_-]{60,80}\r?\n){16}", data):
        raise ValueError("Line-wrapped encoded payload")
    check_content(data)
    checked.add(oid)


def include_versions(floors, other):
    for key, version in other.items():
        floors[key] = max(floors.get(key, 0), version)


class Scan:
    def __init__(self):
        self.checked = set()
        self.manifests = {}
        self.digests = {}
        self.history = {}

    def versions(self, oid):
        if oid not in self.manifests:
            entries = validate_recordings(load_json(git("cat-file", "blob", oid)))
            for item in entries:
                if self.digests.setdefault(item["filename"], item["sha256"]) != item["sha256"]:
                    raise ValueError("Recording filename reused for different content")
            self.manifests[oid] = {item["id"]: item["version"] for item in entries}
        return self.manifests[oid]

    def prior(self, sha):
        # Remember removed entries as well. A later PR cannot reuse their versions.
        if sha not in self.history:
            floor = {}
            for commit in git("rev-list", "--full-history", sha, "--", MANIFEST).decode().splitlines():
                for _, oid in tree(commit, MANIFEST):
                    if oid != LEGACY_BLOB:
                        include_versions(floor, self.versions(oid))
            self.history[sha] = floor
        return self.history[sha]

    def snapshot(self, sha, floor, final):
        manifest = None
        for path, oid in tree(sha):
            try:
                inspect(path, oid, self.checked)
            except ValueError as exc:
                raise ValueError("{} in {}".format(exc, ascii(path))) from None
            if path == MANIFEST:
                manifest = oid
        if not manifest:
            raise ValueError("Missing " + MANIFEST)
        # Permit unchanged legacy data only during the bootstrap commit sequence.
        if manifest == LEGACY_BLOB and not final and not floor:
            return
        current = self.versions(manifest)
        if any(version < floor.get(key, 0) for key, version in current.items()):
            raise ValueError("Recording version decreased")
        include_versions(floor, current)

    def check(self, head, base=None):
        require_commit(head)
        rows = []
        if base is not None:
            require_commit(base)
            if git("rev-parse", "--is-shallow-repository").strip() != b"false":
                raise ValueError("Full history required. Fetch with fetch-depth: 0.")
            rows = git("rev-list", "--reverse", "--topo-order", "--parents",
                       head, "^" + base).decode().splitlines()
        # Validate the final tree even for an empty or backwards revision range.
        if not rows:
            rows = [head]
        baseline = self.prior(base) if base is not None else {}
        for row in rows:
            sha, *parents = row.split()
            floor = {}
            for parent in parents:
                include_versions(floor, self.prior(parent))
            if sha == head:
                include_versions(floor, baseline)
            try:
                self.snapshot(sha, floor, sha == head)
            except ValueError as exc:
                raise ValueError("{}: {}".format(sha[:12], exc)) from None
            self.history[sha] = floor
        print("audio-policy: {} tree(s) checked for {}".format(len(rows), head[:12]))


def check_push(lines):
    for line in lines:
        _, head, _, old = line.split()
        if head == ZERO:  # Deletion
            continue
        if old == ZERO:
            require_commit(head)
            # A fork's origin/main may include the very commits about to be pushed.
            git("merge-base", "--is-ancestor", TRUSTED_BASE, head)
            old = TRUSTED_BASE
        Scan().check(head, old)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--head")
    mode.add_argument("--pre-push", action="store_true")
    args = parser.parse_args()
    if args.pre_push:
        check_push(sys.stdin)
    else:
        Scan().check(args.head, args.base)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        sys.exit("audio-policy: " + str(error))
