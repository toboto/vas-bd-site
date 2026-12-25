"""Exercise the offline command using a temporary, generated test tone."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().with_name('recording_metadata.py')


class MetadataTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def run_tool(self, source, title='示例场景'):
        return subprocess.run(
            [sys.executable, '-B', str(SCRIPT), str(source), '--title', title,
             '--category', '演示', '--description', '合成测试音'],
            cwd=self.folder, capture_output=True, text=True, timeout=30,
        )

    def test_reject_invalid_inputs(self):
        path = self.folder / 'example-v2.mp3'
        path.touch()
        self.assertNotEqual(self.run_tool(path).returncode, 0)
        path.write_bytes(b'not a recording')
        for name in ('Bad-v2.mp3', 'example-v0.mp3', 'example-v01.mp3', 'example.mp3'):
            invalid = self.folder / name
            invalid.write_bytes(b'x')
            self.assertIn('filename', self.run_tool(invalid).stderr)
        symlink = self.folder / 'alias-v1.mp3'
        symlink.symlink_to(path)
        for invalid in (symlink, SCRIPT):
            self.assertIn('outside the repository', self.run_tool(invalid).stderr)
        self.assertIn('contact details', self.run_tool(path, '12345678901').stderr)

    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),
                         'ffmpeg and ffprobe required for synthetic MP3 test')
    def test_synthetic_mp3(self):
        source = self.folder / 'example-call-v2.mp3'
        source.write_bytes(b'not a recording')
        result = self.run_tool(source)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, '')
        source.unlink()
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-f', 'lavfi',
                        '-i', 'sine=frequency=440:duration=1',
                        '-metadata', 'title=PRIVATE_TAG', str(source)], check=True, timeout=15)
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        result = self.run_tool(source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn('PRIVATE_TAG', result.stdout + result.stderr)
        self.assertNotIn(str(self.folder), result.stdout + result.stderr)
        row = json.loads(result.stdout)
        self.assertEqual(row['sha256'], digest)
        self.assertEqual(row['title'], '示例场景')
        self.assertEqual(row['id'], 'example-call')
        self.assertEqual(row['version'], 2)
        self.assertEqual(row['src'], '/audio/example-call-v2.mp3')
        self.assertAlmostEqual(row['duration'], 1.0, delta=0.06)
        self.assertEqual(len(row['waveform']), 64)
        self.assertTrue(all(0 <= n <= 1 for n in row['waveform']))
        self.assertEqual(max(row['waveform']), 1)
        self.assertEqual(list(self.folder.iterdir()), [source])
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), digest)


if __name__ == '__main__':
    unittest.main()
