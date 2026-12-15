"""Small generated BMFF fixtures, plus a real encoding when ffmpeg is available."""
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'deployment'))
from video_check import inspect_video


def uint(value):
    return struct.pack('>I', value)


def box(kind, content=b''):
    return uint(8 + len(content)) + kind + content


def fixture(version=0, kind=b'vide', ticks=30000, pointer=None):
    prefix = box(b'ftyp', b'isom'+uint(0))
    data = box(b'mdat', b'example')
    pointer = len(prefix) + 8 if pointer is None else pointer
    width = 8 if version else 4
    start = bytes([version]) + bytes(3 + width * 2)
    movie = box(b'mvhd', start + uint(1000) + (30000).to_bytes(width, 'big') + bytes(80))
    header = box(b'tkhd', start + uint(1) + uint(0) + ticks.to_bytes(width, 'big')
                 + bytes(52) + uint(1280 << 16) + uint(720 << 16))
    sample = box(b'stsz', uint(0) + uint(7) + uint(1))
    chunk = box(b'stco', uint(0) + uint(1) + uint(pointer))
    media = box(b'mdia', box(b'hdlr', bytes(8) + kind) + box(b'minf', box(b'stbl', sample + chunk)))
    return prefix + data + box(b'moov', movie + box(b'trak', header + media))


class VideoTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'movie.mp4'

    def inspect(self, content, expected=30):
        self.path.write_bytes(content)
        return inspect_video(str(self.path), expected)

    def test_both_header_versions(self):
        for version in (0, 1):
            report = self.inspect(fixture(version))
            self.assertEqual(report['status'], 'pass')
            self.assertEqual((report['duration'], report['width'], report['height']), (30, 1280, 720))

    def test_short_video_long_audio(self):
        self.assertEqual(self.inspect(fixture(ticks=29500))['status'], 'pass')
        self.assertEqual(self.inspect(fixture(ticks=29499))['status'], 'revision')
        self.assertEqual(self.inspect(fixture(), 45)['status'], 'revision')

    def test_corruption(self):
        for data in [b'', fixture()[:-1], fixture(kind=b'soun'), fixture(pointer=123456),
                     uint(1)+b'moov'+bytes(8), uint(4)+b'moov', box(b'free')*12500,
                     fixture()+box(b'moof'), b'not a movie']:
            self.assertEqual(self.inspect(data)['status'], 'unverified')

    @unittest.skipUnless(shutil.which('ffmpeg'), 'Optional real encoder unavailable')
    def test_real_video(self):
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-f', 'lavfi', '-i',
                        'color=c=blue:s=320x180:d=2', '-c:v', 'mpeg4', str(self.path)], check=True)
        self.assertEqual(inspect_video(str(self.path), 2)['status'], 'pass')
        self.assertEqual(inspect_video(str(self.path), 30)['status'], 'revision')
