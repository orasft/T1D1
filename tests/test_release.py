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


class VanillaTests(unittest.TestCase):
    def setUp(self):
        import gzip
        from hashlib import sha256
        from unittest.mock import patch as mock
        from tools import vanilla

        self.kit = vanilla
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.target = self.root / 'private-vanilla'
        self.base = self.root / vanilla.BASE
        self.archive = self.root / vanilla.ARCHIVE
        for name in (vanilla.BOOT, vanilla.VENDOR, vanilla.BASE):
            path = self.root / name
            path.parent.mkdir(exist_ok=True)
            path.write_bytes(b'old')
        self.archive.write_bytes(gzip.compress(b'new', mtime=0))
        values = {'bvN': sha256(b'new').hexdigest(), 'MIN-RU': sha256(b'old').hexdigest()}
        self.enterContext(mock.object(vanilla, 'PROFILES', values))
        self.enterContext(mock.object(vanilla, 'SIZES', dict.fromkeys(values, 3)))
        self.enterContext(mock.object(vanilla, 'ARCHIVE_SHA256', sha256(self.archive.read_bytes()).hexdigest()))
        self.check = self.enterContext(mock.object(vanilla, 'check'))
        self.fsck = self.enterContext(mock('tools.vanilla.subprocess.run'))
        self.inventory = self.enterContext(mock.object(vanilla, 'inventory', side_effect=[
            [('browser',), ('home',)], [('store',), ('home',)]]))

    def test_pair(self):
        import gzip
        import json
        from hashlib import sha256

        self.kit.prepare(self.root, self.target)
        report = json.loads((self.target / 'manifest.json').read_text())
        self.assertEqual(report['system_apk_packages'],
                         {'added': ['browser'], 'removed': ['store'], 'common_count': 1})
        self.assertEqual(report['partition'], 'system_a')
        self.assertEqual(self.check.call_count, 2)
        for profile, data in [('MIN-RU', b'old'), ('bvN', b'new')]:
            path = self.target / report['images'][profile]['file']
            self.assertEqual(gzip.decompress(path.read_bytes()), data)
        lines = (self.target / 'SHA256SUMS').read_text().splitlines()
        self.assertEqual(len(lines), 3)
        for line in lines:
            checksum, name = line.split()
            self.assertEqual(sha256((self.target / name).read_bytes()).hexdigest(), checksum)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            self.kit.prepare(self.root, self.target)

    def test_reject_swapped_base(self):
        self.base.write_bytes(b'new')
        with self.assertRaisesRegex(ValueError, 'MIN-RU: wrong SHA'):
            self.kit.prepare(self.root, self.target)
        self.fsck.assert_not_called()
        self.assertFalse(self.target.exists())

    def test_bad_archive(self):
        self.archive.write_bytes(b'broken')
        with self.assertRaisesRegex(ValueError, 'archive: wrong SHA'):
            self.kit.prepare(self.root, self.target)
        self.inventory.assert_not_called()
        self.assertFalse(self.target.exists())

    def test_bad_raw(self):
        self.kit.PROFILES['bvN'] = self.kit.PROFILES['MIN-RU']
        with self.assertRaisesRegex(ValueError, 'bvN: wrong SHA'):
            self.kit.prepare(self.root, self.target)
        self.assertFalse(self.target.exists())

    def test_failed_check_keeps_output_absent(self):
        from subprocess import CalledProcessError
        self.fsck.side_effect = [None, CalledProcessError(4, 'e2fsck')]
        with self.assertRaises(CalledProcessError):
            self.kit.prepare(self.root, self.target)
        self.assertFalse(self.target.exists())


class ReturnKitTests(unittest.TestCase):
    def setUp(self):
        import gzip
        from hashlib import sha256
        from unittest.mock import patch as mock
        from tools import vanilla, release

        self.kit = vanilla
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.target = self.root / 'private-min-ru'
        self.archive = self.root / vanilla.RETURN_FILES[vanilla.RESTORE]
        for name, value in [(vanilla.BOOT, b'ANDROID!'), (vanilla.VENDOR, b'VNDRBOOT'),
                            (vanilla.BENCH_BOOT, b'patched'),
                            (vanilla.RETURN_FILES[vanilla.RESTORE], gzip.compress(b'old'))]:
            path = self.root / name
            path.parent.mkdir(exist_ok=True)
            if name == vanilla.BOOT:
                value += bytes(32) + bytes([4, 0, 0, 0])
            path.write_bytes(value)
            if name in (vanilla.BOOT, vanilla.VENDOR):
                self.enterContext(mock.dict(release.LAYOUT, {name: (len(value), 0, value[:8])}))
                self.enterContext(mock.dict(release.SUMS, {name: sha256(value).hexdigest()}))
        self.enterContext(mock.object(vanilla, 'BENCH_SHA256', sha256(b'patched').hexdigest()))
        self.enterContext(mock.dict(vanilla.PROFILES, {'MIN-RU': sha256(b'old').hexdigest()}))
        self.enterContext(mock.dict(vanilla.SIZES, {'MIN-RU': 3}))

    def test_return_is_standalone(self):
        self.kit.save_return(self.root, self.target)
        self.archive.unlink()
        self.kit.verify_return(self.target)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            self.kit.save_return(self.root, self.target)
        (self.target / 'SHA256SUMS').write_text('')
        with self.assertRaisesRegex(ValueError, 'checksums'):
            self.kit.verify_return(self.target)

    def test_reject_foreign_images_even_with_fresh_checksums(self):
        import gzip
        for name, value in [(self.kit.RESTORE, gzip.compress(b'new')),
                            (self.kit.RESTORE, gzip.compress(b'old+')),
                            (self.kit.BENCH_BOOT, (self.root / self.kit.BOOT).read_bytes()),
                            (self.kit.BOOT, b'patched'), (self.kit.VENDOR, b'VNDRBOOt')]:
            path = self.archive if name == self.kit.RESTORE else self.root / name
            original = path.read_bytes()
            with self.subTest(name=name):
                path.write_bytes(value)
                with self.assertRaises(ValueError):
                    self.kit.save_return(self.root, self.target)
                self.assertFalse(self.target.exists())
            path.write_bytes(original)

    def test_reject_links_and_missing_files(self):
        self.kit.save_return(self.root, self.target)
        path = self.target / self.kit.RESTORE
        path.unlink()
        with self.assertRaisesRegex(ValueError, 'contents'):
            self.kit.verify_return(self.target)
        path.symlink_to(self.archive)
        with self.assertRaisesRegex(ValueError, 'invalid file'):
            self.kit.verify_return(self.target)
