"""Generate one public metadata row offline from an approved, external MP3."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
from release import validate_recordings


ROOT = Path(__file__).resolve().parents[1]
MAX_BYTES = 32 * 1024 * 1024
MAX_SECONDS = 30 * 60
RATE = 8000


def media_tool(command, data):
    # Neither tool gets a filesystem path, network protocol or metadata output.
    try:
        return subprocess.run(
            command, input=data, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            env={k: v for k, v in os.environ.items() if k != 'FFREPORT'},
            check=True, timeout=45,
        ).stdout
    except FileNotFoundError:
        raise ValueError('Install ffprobe and ffmpeg before generating metadata') from None
    except (subprocess.TimeoutExpired, subprocess.CalledProcessError):
        raise ValueError('Cannot process this file as a bounded MP3 recording') from None


def measure(data):
    source = ['-v', 'error', '-threads', '1', '-max_alloc', str(MAX_BYTES),
              '-protocol_whitelist', 'pipe', '-format_whitelist', 'mp3', '-i', 'pipe:0']
    probe = media_tool(['ffprobe', '-of', 'json', '-show_entries',
                        'stream=codec_type,codec_name', *source], data)
    streams = json.loads(probe).get('streams', [])
    if (len(streams) != 1 or streams[0].get('codec_type') != 'audio'
            or streams[0].get('codec_name') != 'mp3'):
        raise ValueError('Expected one MP3 audio stream without cover art')
    # At most 14.5 MB of decoded, mono, unsigned 8-bit samples. Silence is 128.
    pcm = media_tool(['ffmpeg', '-nostdin', '-xerror', *source, '-map', '0:a:0',
                      '-vn', '-sn', '-dn', '-ac', '1', '-ar', str(RATE),
                      '-t', str(MAX_SECONDS + 1), '-f', 'u8', 'pipe:1'], data)
    n = len(pcm)
    if not 64 <= n <= RATE * MAX_SECONDS:
        raise ValueError('Empty, too short or over 30 minutes')
    peaks = []
    for i in range(64):
        block = pcm[i * n // 64:(i + 1) * n // 64]
        peaks.append(max(128 - min(block), max(block) - 128))
    peak = max(peaks) or 1
    return round(n / RATE, 3), [round(p / peak, 3) for p in peaks]


def generate(path, title, category, description):
    if (path.is_symlink() or not path.is_file() or ROOT in path.resolve().parents
            or not 0 < path.stat().st_size <= MAX_BYTES):
        raise ValueError('Use a nonempty regular MP3 outside the repository, up to 32 MiB')
    match = re.fullmatch(r'([a-z0-9]+(?:-[a-z0-9]+)*)-v([1-9][0-9]*)\.mp3', path.name)
    if not match:
        raise ValueError('Expected a filename like insurance-wechat-v2.mp3')
    for text in (match[1], title, category, description):
        if not text.strip() or re.search(r'https?://|@|\d{7}|[\r\n]', text, re.I):
            raise ValueError('Use approved public labels without links or contact details')
    # Hash and decode the very same bytes. No recording or sidecar is written.
    with path.open('rb') as stream:
        data = stream.read(MAX_BYTES + 1)
    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError('Invalid recording size')
    duration, waveform = measure(data)
    result = dict(id=match[1], version=int(match[2]), title=title, category=category,
                  description=description, src='/audio/' + path.name,
                  sha256=hashlib.sha256(data).hexdigest(), duration=duration, waveform=waveform)
    validate_recordings([result])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file', type=Path)
    for key in ('title', 'category', 'description'):
        parser.add_argument('--' + key, required=True, help='Reviewed public text only')
    args = parser.parse_args()
    try:
        row = generate(args.file, args.title, args.category, args.description)
    except OSError:
        parser.error('Cannot access the recording or run the media tools')
    except ValueError as exc:
        parser.error(str(exc))
    print(json.dumps(row, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
