from pathlib import Path
import tempfile
import unittest
from tools.release import patch, check, verify_factory, BOOT, FACTORY, FILES, SUMS, VENDOR, ROOT


class ReleaseTests(unittest.TestCase):
    def test_patch(self):
        with tempfile.TemporaryDirectory() as d:
            first, second = Path(d)/'a', Path(d)/'b'
            patch(first)
            patch(second)
            self.assertEqual(first.read_bytes(), second.read_bytes())
        for name in FILES:
            self.assertIn(Path(name).suffix, {'.py', '.md', '.sh', '.txt', '.sha256', ''})
        self.assertIn('docs/ota.md', FILES)
        self.assertEqual((ROOT/'vendor2/check.sha256').read_text().split(), [SUMS[VENDOR], VENDOR])

    def test_bad_image(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'boot.img'
            path.write_bytes(b'ANDROID!')
            with self.assertRaisesRegex(ValueError, 'size'):
                check(path, BOOT)
            with path.open('wb') as f:
                f.truncate(67108864)
            with self.assertRaisesRegex(ValueError, 'header'):
                check(path, BOOT)
            with path.open('r+b') as f:
                f.write(b'ANDROID!')
                f.seek(40)
                f.write(bytes([4]))
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                check(path, BOOT)

    def test_missing_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'nonexistent.img'
            with self.assertRaisesRegex(ValueError, 'not found'):
                check(path, BOOT)

    def test_verify_factory(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'vendor_boot.img'
            path.write_bytes(b'VNDRBOOT\x04\0\0\0' + b'\x00' * 104857588)
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                verify_factory(path)
