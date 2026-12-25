"""Exercise the CI artifact and receiver in a temporary site using synthetic data."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import release


def rewrite_zip(changes):
    """Replace entries in memory; no test payload ever goes into the CI artifact."""
    buf = io.BytesIO()
    with zipfile.ZipFile('site.zip') as original, zipfile.ZipFile(buf, 'w') as output:
        for name in original.namelist():
            if name not in changes:
                output.writestr(name, original.read(name))
        for name, content in changes.items():
            output.writestr(name, content)
    return buf.getvalue()


class ArchiveTest(unittest.TestCase):
    def setUp(self):
        self.records = release.load_json(Path('src/data/recordings.json').read_bytes())

    def test_export_matches_source(self):
        with zipfile.ZipFile('site.zip') as archive:
            self.assertEqual(release.check(archive), release.validate_recordings(self.records))
            self.assertNotIn('audio.txt', archive.namelist())
            self.assertFalse(any(name.startswith('audio/') for name in archive.namelist()))

    def test_metadata(self):
        first = self.records[0]
        updated = dict(first, id='new-demo', version=2, src='/audio/new-demo-v2.mp3')
        self.assertEqual(release.validate_recordings([updated])[0]['filename'], 'new-demo-v2.mp3')
        for change in (dict(version=True), dict(version=0), dict(sha256='A' * 64), dict(extra=1),
                       dict(title=' '), dict(title='12345678'), dict(category=None), dict(id='../escape'), dict(src='/audio/new-demo.mp3'),
                       dict(src='/audio/../new-demo-v2.mp3'), dict(src='https://example.invalid/demo.mp3'),
                       dict(duration=False), dict(duration=float('inf')), dict(waveform=[1] * 63),
                       dict(waveform=[2] * 64), dict(description='data:' + 'audio/mpeg;base64,xx')):
            with self.subTest(field=list(change)), self.assertRaises(ValueError):
                release.validate_recordings([dict(updated, **change)])
        with self.assertRaises(ValueError):
            release.validate_recordings([first, first])
        with self.assertRaises(ValueError):
            release.load_json('{"version":1,"version":2}')

    def test_reject_bad_archives(self):
        link = zipfile.ZipInfo('_next/static/chunks/link.js')
        link.external_attr = 0o120777 << 16
        for name, payload in [
            ('audio/x.mp3', b'x'), ('audio.txt', b'x'), ('../index.html', b'x'),
            ('_next/static/../escape.js', b'x'), ('/index.html', b'x'),
            ('images/product-hero.webp', b'replaced'), ('product-introduction.pdf', b'replaced'),
            ('index.html', b'ID3...'), ('index.html', b'PK\x03\x04'), ('index.html', b'X\x00Y'),
            ('index.html', b'data:' + b'audio/wav;base64,...'), ('index.html', b''),
            (release.MANIFEST, b'[]'), (link, b'index.html'),
        ]:
            with self.subTest(entry=str(name)), zipfile.ZipFile(io.BytesIO(rewrite_zip({name: payload}))) as z:
                with self.assertRaises(ValueError):
                    release.check(z)


# The production command has no environment switch to choose an approval registry.
# Override the module constant only inside this isolated test subprocess.
RECEIVER = """
import importlib.util, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location('receiver', sys.argv[1])
receiver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(receiver)
root = Path(sys.argv[2])
receiver.APPROVAL_FILE = root / 'approved.json'
receiver.deploy(root)
"""


class PublishTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.audio = self.root / 'shared/audio'
        self.audio.mkdir(parents=True)
        (self.root / 'releases').mkdir()
        self.current = self.root / 'current'
        self.registry = self.root / 'approved.json'
        with zipfile.ZipFile('site.zip') as archive:
            self.manifest = release.check(archive)
        for item in self.manifest:
            body = ('Synthetic fixture for ' + item['id']).encode()
            item['sha256'] = hashlib.sha256(body).hexdigest()
            (self.audio / item['filename']).write_bytes(body)
        self.first = self.manifest[0]
        self.sample = self.audio / self.first['filename']
        self.attempt = 0

    def publish(self, ok=False, command=None):
        self.attempt += 1
        before = self.current.resolve()
        args = [sys.executable, '-I', '-B', '-c', RECEIVER, release.__file__, str(self.root)]
        result = subprocess.run(
            args, env=dict(os.environ, SSH_ORIGINAL_COMMAND=command or
                           'publish {}-1-{}'.format('a' * 40, self.attempt)),
            input=rewrite_zip({release.MANIFEST: json.dumps(self.manifest)}),
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        if ok:
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotEqual(self.current.resolve(), before)
            self.assertTrue(self.current.is_symlink())
            self.assertTrue((self.current / 'index.html').is_file())
            self.assertFalse((self.current / release.MANIFEST).exists())
            for entry in self.manifest:
                link = self.current / 'audio' / entry['filename']
                self.assertTrue(link.is_symlink())
                self.assertEqual(link.resolve(), self.audio / entry['filename'])
        else:
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(self.current.resolve(), before)

    def test_approval_and_version_switch(self):
        self.publish()  # Missing independent approval registry
        self.assertFalse(os.path.lexists(self.current))
        self.registry.write_text(json.dumps(self.manifest))
        self.publish(command='unexpected command')
        self.publish(ok=True)
        self.registry.write_text('[]')
        self.publish()  # Revoked
        self.registry.write_text(json.dumps(self.manifest))
        updated = dict(self.first, version=self.first['version'] + 1)
        updated['filename'] = '{}-v{}.mp3'.format(updated['id'], updated['version'])
        updated['sha256'] = hashlib.sha256(b'synthetic replacement').hexdigest()
        (self.audio / updated['filename']).write_bytes(b'synthetic replacement')
        self.manifest[0] = updated
        self.publish()  # File exists but version not approved
        self.registry.write_text(json.dumps(self.manifest + [self.first]))
        self.publish(ok=True)
        self.assertFalse((self.current / 'audio' / self.first['filename']).exists())

    def test_bad_file_keeps_current(self):
        self.registry.write_text(json.dumps(self.manifest))
        self.publish(ok=True)
        self.sample.write_bytes(b'wrong content')
        self.publish()
        self.first['sha256'] = hashlib.sha256(b'wrong content').hexdigest()
        self.publish()  # Updating the archive digest alone is insufficient
        self.registry.write_text(json.dumps(self.manifest))
        self.sample.write_bytes(b'')
        self.publish()
        self.sample.unlink()
        self.publish()
        self.sample.symlink_to(self.registry)
        self.publish()


if __name__ == '__main__':
    unittest.main()
