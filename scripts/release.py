"""Pack a static export in CI, or receive it via an SSH forced command (Python 3.6+)."""
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import zipfile


MAX_BYTES = 64 * 1024 * 1024


def check(archive):
    files = archive.infolist()
    if len(files) > 2000 or sum(f.file_size for f in files) > MAX_BYTES:
        sys.exit("Release too large")
    for f in files:
        path = Path(f.filename)
        if (path.is_absolute() or any(p.startswith('.') for p in path.parts)
                or path.parts[0] == 'audio' or path.suffix.lower() in {'.mp3', '.wav'}):
            sys.exit("Unexpected file in release: " + f.filename)
    for name in ('index.html', 'index.txt', 'images/product-hero.webp', 'product-introduction.pdf'):
        if not archive.getinfo(name).file_size:
            sys.exit("Empty file: " + name)
    for ext in ('.css', '.js'):
        if not any(f.filename.startswith('_next/static/') and f.filename.endswith(ext) for f in files):
            sys.exit("Missing static files: " + ext)
    names = archive.read('audio.txt').decode('ascii').splitlines()
    if not names or len(names) != len(set(names)) or not all(
            re.fullmatch(r'[a-zA-Z0-9_-]+\.mp3', name) for name in names):
        sys.exit("Invalid recording list")
    return names


def pack(target):
    recordings = json.loads(Path('src/data/recordings.json').read_text(encoding='utf-8'))
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in Path('out').rglob('*'):
            name = path.relative_to('out')
            if name.parts[0] != 'audio' and path.is_file() and not path.is_symlink():
                archive.write(str(path), str(name))
        names = [item['src'][len('/audio/'):] for item in recordings if item['src'].startswith('/audio/')]
        if len(names) != len(recordings):
            sys.exit("Expected local /audio/ paths")
        archive.writestr('audio.txt', '\n'.join(names))
    with zipfile.ZipFile(target) as archive:
        print("Checked export for {} recordings (audio excluded)".format(len(check(archive))))


def deploy(root):
    match = re.fullmatch(r'publish ([0-9a-f]{40}-[0-9]+-[0-9]+)', os.getenv('SSH_ORIGINAL_COMMAND', ''))
    releases = root / 'releases'
    audio = root / 'shared/audio'
    current = root / 'current'
    if not match or len(root.parts) < 3 or not root.is_absolute() or any(
            not path.is_dir() or path.resolve() != path for path in (releases, audio)):
        sys.exit("Invalid command or unconfigured site directory")
    if current.exists() and not current.is_symlink():
        sys.exit("Refusing to replace a non-symlink current")
    data = sys.stdin.buffer.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        sys.exit("Upload too large")
    os.umask(0o022)
    release = releases / match.group(1)
    with tempfile.TemporaryDirectory(dir=str(releases)) as temp:
        site = Path(temp) / 'site'
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = check(archive)
            for entry in archive.infolist():
                if entry.filename != 'audio.txt':
                    archive.extract(entry, str(site))
        (site / 'audio').mkdir()
        for name in names:
            source = audio / name
            if source.is_symlink() or not source.is_file() or not source.stat().st_size or not os.access(str(source), os.R_OK):
                sys.exit("Missing or unreadable recording: " + name)
            (site / 'audio' / name).symlink_to(source)
        site.rename(release)
        link = Path(temp) / 'current'
        link.symlink_to(release)
        link.replace(current)
        print("Published " + release.name)


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('pack', 'deploy'):
        sys.exit('Usage: release.py pack FILE | deploy SITE_ROOT')
    if sys.argv[1] == 'pack':
        pack(sys.argv[2])
    else:
        deploy(Path(sys.argv[2]))
