"""Exercise the CI-built site.zip against an isolated site with fake recordings."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile


class ReleaseTest(unittest.TestCase):
    def test_publish_and_preserve_current(self):
        recordings = json.loads(Path('src/data/recordings.json').read_text(encoding='utf-8'))
        names = [Path(item['src']).name for item in recordings]
        with zipfile.ZipFile('site.zip') as archive:
            self.assertEqual(archive.read('audio.txt').decode('ascii').splitlines(), names)
            for path in archive.namelist():
                self.assertFalse(path.lower().endswith(('.mp3', '.wav')), path)

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            audio = root / 'shared/audio'
            current = root / 'current'
            audio.mkdir(parents=True)
            (root / 'releases').mkdir()

            def publish(attempt):
                command = 'publish {}-1-{}'.format('a' * 40, attempt)
                return subprocess.run(
                    [sys.executable, '-I', str(Path(__file__).with_name('release.py')), 'deploy', str(root)],
                    env=dict(os.environ, SSH_ORIGINAL_COMMAND=command),
                    input=Path('site.zip').read_bytes(), stderr=subprocess.PIPE,
                )

            self.assertNotEqual(publish(1).returncode, 0)
            self.assertFalse(os.path.lexists(str(current)))

            for name in names:
                (audio / name).write_bytes(b'fake audio')
            result = publish(2)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(current.is_symlink())
            active = current.resolve()
            self.assertTrue((current / 'index.html').is_file())
            for name in names:
                self.assertEqual((current / 'audio' / name).resolve(), audio / name)

            (audio / names[-1]).write_bytes(b'')
            self.assertNotEqual(publish(3).returncode, 0)
            self.assertEqual(current.resolve(), active)
            self.assertTrue((current / 'index.html').is_file())


if __name__ == '__main__':
    unittest.main()
