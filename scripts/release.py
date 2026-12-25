"""Build the static site archive or receive it via a forced SSH command (Python 3.8+)."""
import hashlib
import io
import json
import math
import os
from pathlib import Path
import re
import stat
import sys
import tempfile
import zipfile


MAX_BYTES = 64 * 1024 * 1024
MANIFEST = 'recordings-manifest.json'
APPROVAL_FILE = Path('/etc/vas-bd-site/approved.json')
BINARY_HASHES = {
    'images/product-hero.webp': '52cf0dcd55e2142ba5ea7d95d2ccaa3be4320c298da239b23e86d52448f9a961',
    'product-introduction.pdf': '92d5d28a1ba34fe1e2bb783e012194d77e39260ec7a61d68b312481be2342743',
}
# Preserve URLs from the first release. Every replacement gets a new filename.
LEGACY_IDS = {
    'insurance-wechat', 'service-follow-up', 'campaign-notice', 'customer-recall-booked',
    'customer-recall-unfamiliar', 'maintenance-reminder', 'dcc-booked',
}


def load_json(data):
    """Reject ambiguous objects rather than silently choosing the last field."""
    def unique(pairs):
        if len(pairs) != len(dict(pairs)):
            raise ValueError('Duplicate JSON field')
        return dict(pairs)

    def invalid(_):
        raise ValueError('Non-finite JSON number')

    check_content(data.encode('utf-8') if isinstance(data, str) else data)
    return json.loads(data, object_pairs_hook=unique, parse_constant=invalid)


def validate_manifest(entries):
    """Validate an approval registry. It may include several versions of an ID."""
    if not isinstance(entries, list):
        raise ValueError('Expected recording list')
    seen = set()
    for item in entries:
        if not isinstance(item, dict) or set(item) != {'id', 'version', 'filename', 'sha256'}:
            raise ValueError('Invalid recording manifest fields')
        key, version, digest = item['id'], item['version'], item['sha256']
        if (not isinstance(key, str) or not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', key)
                or type(version) is not int or version < 1
                or not isinstance(digest, str) or not re.fullmatch(r'[0-9a-f]{64}', digest)):
            raise ValueError('Invalid recording ID, version or SHA-256')
        legacy = key in LEGACY_IDS and version == 1
        name = key + '.mp3' if legacy else '{}-v{}.mp3'.format(key, version)
        if item['filename'] != name or len(name) > 255 or name in seen:
            raise ValueError('Invalid or duplicate recording filename')
        seen.add(name)
    return entries


def _active_manifest(entries):
    validate_manifest(entries)
    if not entries or len({item['id'] for item in entries}) != len(entries):
        raise ValueError('Expected one active version per recording ID')
    return entries


def validate_recordings(records):
    """Convert public UI data into the exact list the receiver must authorize."""
    def number(value):
        return type(value) is int or (type(value) is float and math.isfinite(value))

    text_fields = ('title', 'category', 'description')
    fields = {'id', 'version', 'sha256', 'src', 'duration', 'waveform', *text_fields}
    if not isinstance(records, list):
        raise ValueError('Expected recording array')
    manifest = []
    for row in records:
        if not isinstance(row, dict) or set(row) != fields:
            raise ValueError('Invalid recording fields')
        if any(not isinstance(row[k], str) or not row[k].strip() for k in text_fields):
            raise ValueError('Recording requires a title, category and description')
        for field in (*text_fields, 'id'):
            if not isinstance(row[field], str) or re.search(r'https?://|@|\d{7}|[\r\n]', row[field], re.I):
                raise ValueError('Expected public labels without links or contact details')
            check_content(row[field].encode('utf-8'))
        wave = row['waveform']
        if (not number(row['duration']) or not 0 < row['duration'] <= 1800
                or not isinstance(wave, list) or len(wave) != 64
                or not all(number(v) and 0 <= v <= 1 for v in wave)):
            raise ValueError('Invalid recording duration or waveform')
        if not isinstance(row['src'], str) or not row['src'].startswith('/audio/'):
            raise ValueError('Expected local /audio/ recording path')
        manifest.append(dict(id=row['id'], version=row['version'],
                             filename=row['src'][len('/audio/'):], sha256=row['sha256']))
    return _active_manifest(manifest)


def check_content(data: bytes):
    """Reject media, archives and common embedded payloads in expected text files."""
    if (data.startswith((b'ID3', b'OggS', b'fLaC', b'MThd', b'#!AMR', b'.snd', b'FORM',
                         b'RIFF', b'wvpk', b'MAC ', b'PK\x03\x04', b'PK\x05\x06', b'PK\x07\x08',
                         b'\x1f\x8b', b'7z\xbc\xaf', b'Rar!', b'BZh', b'\xfd7zXZ', b'\x1aE\xdf\xa3'))
            or data[4:8] == b'ftyp' or data[257:262] == b'ustar'
            or re.search(rb'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', data)):
        raise ValueError('Binary media or archive is not permitted')
    data.decode('utf-8', errors='strict')
    if (re.search(rb'(?im)^[ \t]*version https://git-lfs\.github\.com/spec/v1[ \t\r]*$', data)
            or re.search(rb'(?i)data:\s*(?:audio/|video/|application/(?:ogg|octet-stream))', data)
            or re.search(rb'(?<![\w+/])(?:SUQz|T2dnU|UklGR|ZkxhQ)[A-Za-z0-9+/_-]{8}', data)
            or re.search(rb'[A-Za-z0-9+/_-]{1024}', data)):
        raise ValueError('LFS pointer or embedded payload is not permitted')


def check(archive):
    """Validate every entry before creating any files in the release directory."""
    files = archive.infolist()
    if len(files) > 2000 or sum(f.file_size for f in files) > MAX_BYTES:
        raise ValueError('Release too large')
    names = set()
    required = {'index.html', 'index.txt', MANIFEST, *BINARY_HASHES}
    for entry in files:
        name = entry.filename
        if (name != entry.orig_filename or name.lower() in names
                or stat.S_IFMT(entry.external_attr >> 16) not in (0, stat.S_IFREG)
                or entry.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                or entry.flag_bits & 1):
            raise ValueError('Duplicate or unsafe ZIP entry')
        names.add(name.lower())
        if name in BINARY_HASHES:
            if hashlib.sha256(archive.read(entry)).hexdigest() != BINARY_HASHES[name]:
                raise ValueError('Product image or PDF differs from approved version')
        elif name == MANIFEST:
            manifest = _active_manifest(load_json(archive.read(entry).decode('utf-8')))
        elif (name in {'index.html', 'index.txt', '404.html', '_not-found.html',
                       '_not-found.txt', 'icon.svg'}
              or re.fullmatch(r'(?:_not-found/)?__next\.[A-Za-z0-9_.-]+\.txt', name)
              or re.fullmatch(r'_next/static/[\w-]+/[A-Za-z0-9_-][A-Za-z0-9_.-]*\.(?:js|css|svg)',
                              name, re.ASCII)):
            check_content(archive.read(entry))
        else:
            raise ValueError('Unexpected static file path')
        if name in required and not entry.file_size:
            raise ValueError('Empty required file')
    if not required.issubset(names) or not all(
            any(n.endswith(ext) and n.startswith('_next/static/') for n in names)
            for ext in ('.css', '.js')):
        raise ValueError('Incomplete static release')
    return manifest


def pack(target):
    records = load_json(Path('src/data/recordings.json').read_text(encoding='utf-8'))
    manifest = validate_recordings(records)
    export = Path('out')
    if export.is_symlink() or not export.is_dir():
        raise ValueError('Invalid static export directory')
    # Check in memory. Never write a rejected audio file into an artifact.
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as archive:
        remaining = MAX_BYTES
        for path in sorted(export.rglob('*')):
            if path.is_symlink():
                raise ValueError('Symlinks are not permitted in the static export')
            if path.is_dir():
                continue
            if not path.is_file() or path.stat().st_size > remaining:
                raise ValueError('Invalid or oversized export')
            remaining -= path.stat().st_size
            archive.write(str(path), path.relative_to(export).as_posix())
        archive.writestr(MANIFEST, json.dumps(manifest, separators=(',', ':')))
    with zipfile.ZipFile(buf) as archive:
        check(archive)
    Path(target).write_bytes(buf.getvalue())
    print('Checked export for {} recordings (audio excluded)'.format(len(manifest)))


def verify_audio(audio, manifest):
    """Require a separate operator approval and verify the precise server bytes."""
    if APPROVAL_FILE.is_symlink() or not APPROVAL_FILE.is_file():
        raise ValueError('Missing approval registry')
    approved = validate_manifest(load_json(APPROVAL_FILE.read_text(encoding='utf-8')))
    approved_by_name = {item['filename']: item for item in approved}
    for item in _active_manifest(manifest):
        name = item['filename']
        if approved_by_name.get(name) != item:
            raise ValueError('Recording not approved: ' + name)
        source = audio / name
        if (source.is_symlink() or not source.is_file()
                or not 0 < source.stat().st_size <= 32 * 1024 * 1024):
            raise ValueError('Missing, empty or oversized recording: ' + name)
        digest = hashlib.sha256()
        with source.open('rb') as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''):
                digest.update(block)
        if digest.hexdigest() != item['sha256']:
            raise ValueError('Recording checksum mismatch: ' + name)


def deploy(root):
    match = re.fullmatch(r'publish ([0-9a-f]{40}-[0-9]+-[0-9]+)', os.getenv('SSH_ORIGINAL_COMMAND', ''))
    releases = root / 'releases'
    audio = root / 'shared/audio'
    current = root / 'current'
    if not match or len(root.parts) < 3 or not root.is_absolute() or any(
            not path.is_dir() or path.resolve() != path for path in (releases, audio)):
        raise ValueError('Invalid command or unconfigured site directory')
    if os.path.lexists(current) and not current.is_symlink():
        raise ValueError('Refusing to replace a non-symlink current')
    data = sys.stdin.buffer.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError('Upload too large')
    os.umask(0o022)
    release = releases / match.group(1)
    if os.path.lexists(release):
        raise ValueError('Release already exists')
    with tempfile.TemporaryDirectory(dir=str(releases)) as temp:
        site = Path(temp) / 'site'
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            manifest = check(archive)
            for entry in archive.infolist():
                if entry.filename != MANIFEST:
                    archive.extract(entry, str(site))
        verify_audio(audio, manifest)
        (site / 'audio').mkdir()
        for item in manifest:
            name = item['filename']
            (site / 'audio' / name).symlink_to(audio / name)
        site.rename(release)
        link = Path(temp) / 'current'
        link.symlink_to(release)
        link.replace(current)
        print('Published ' + release.name)


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('pack', 'deploy'):
        sys.exit('Usage: release.py pack FILE | deploy SITE_ROOT')
    try:
        if sys.argv[1] == 'pack':
            pack(Path(sys.argv[2]))
        else:
            deploy(Path(sys.argv[2]))
    except (ValueError, OSError, zipfile.BadZipFile) as exc:
        sys.exit(str(exc))
