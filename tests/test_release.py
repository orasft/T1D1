import hashlib
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest import mock
import zipfile
from stock import check_super
from tools import release
from tools.release import patch, check, verify_factory, BOOT, FACTORY, FILES, SUMS, VENDOR, ROOT


class FactorySuperTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.root / 'stock').mkdir()
        self.output = self.root / 'stock/system_a.img'
        self.raw = self.root / 'super.raw'
        self.system = b'S' * 1024
        vendor = b'V' * 512
        self.data = b'H' * 512 + self.system + bytes(512) + vendor + bytes(512)
        self.raw.write_bytes(self.data)
        self.parts = (
            ('system_a', 1, len(self.system), hashlib.sha256(self.system).hexdigest()),
            ('vendor_a', 4, len(vendor), hashlib.sha256(vendor).hexdigest()),
        )
        self.enterContext(mock.patch.multiple(
            check_super, ROOT=self.root, PARTITIONS=self.parts,
            RAW_SIZE=len(self.data), RAW_SHA256=hashlib.sha256(self.data).hexdigest()))

    def factory_inputs(self):
        from tools import vanilla

        self.kit = vanilla
        self.target = self.root / 'private-stock'
        for key, header in [(BOOT, b'ANDROID!'), (FACTORY, b'VNDRBOOT'), (release.SUPER, b'sparse')]:
            data = header + (bytes(32) + bytes([4, 0, 0, 0]) if key == BOOT else b'')
            if key == FACTORY:
                data += b'stock'
            (self.root / key).write_bytes(data)
            self.enterContext(mock.patch.dict(release.LAYOUT, {key: (len(data), 0, header)}))
            self.enterContext(mock.patch.dict(release.SUMS, {key: hashlib.sha256(data).hexdigest()}))

        def expand(args, **kwargs):
            if args[0] == 'simg2img':
                self.assertEqual(args[1].read_bytes(), b'sparse')
                args[2].write_bytes(self.raw.read_bytes())
            else:
                self.assertEqual(args, ['sha256sum', '-c', 'SHA256SUMS'])
        self.enterContext(mock.patch.object(vanilla.subprocess, 'run', side_effect=expand))

    def test_standalone_stock_without_google_or_build(self):
        self.factory_inputs()
        self.kit.save_return(self.root, self.target, stock=True)
        for key in self.kit.STOCK_FILES.values():
            (self.root / key).unlink()
        self.kit.verify_return(self.target, stock=True)
        self.assertEqual({p.name for p in self.target.iterdir()},
                         {'boot.img', 'vendor_boot.img', 'super.img', 'SHA256SUMS'})
        with self.assertRaisesRegex(ValueError, 'already exists'):
            self.kit.save_return(self.root, self.target, stock=True)
        with self.assertRaisesRegex(ValueError, 'contents'):
            self.kit.verify_return(self.target)
        self.assertFalse(self.output.exists())

    def test_stock_rejects_bad_gap_without_publishing(self):
        self.factory_inputs()
        self.raw.write_bytes(self.data[:-1] + b'!')
        with self.assertRaisesRegex(ValueError, 'full super'):
            self.kit.save_return(self.root, self.target, stock=True)
        self.assertFalse(self.target.exists())
        self.assertEqual(set(self.root.iterdir()), {self.raw, self.root / 'stock'})

    def test_stock_rejects_replaced_vendor_and_linked_inputs(self):
        self.factory_inputs()
        vendor = self.root / FACTORY
        original = self.root / 'backup'
        vendor.rename(original)
        vendor.symlink_to(original)
        with self.assertRaisesRegex(ValueError, 'invalid input'):
            self.kit.save_return(self.root, self.target, stock=True)
        vendor.unlink()
        original.rename(vendor)
        self.kit.save_return(self.root, self.target, stock=True)
        (self.target / 'vendor_boot.img').write_bytes(b'VNDRBOOTpatch')
        (self.target / 'SHA256SUMS').unlink()
        release.sums(self.target)
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            self.kit.verify_return(self.target, stock=True)

    def test_stock_expansion_failure_keeps_output_absent(self):
        self.factory_inputs()
        self.kit.subprocess.run.side_effect = [None, subprocess.CalledProcessError(1, 'simg2img')]
        with self.assertRaises(subprocess.CalledProcessError):
            self.kit.save_return(self.root, self.target, stock=True)
        self.assertEqual(set(self.root.iterdir()), {self.raw, self.root / 'stock'})

    def test_verify_and_save_once(self):
        check_super.verify(self.raw)
        self.assertFalse(self.output.exists())
        check_super.verify(self.raw, True)
        self.assertEqual(self.output.read_bytes(), self.system)
        self.assertEqual(self.output.stat().st_mode & 0o777, 0o600)
        self.output.write_bytes(b'keep')
        with self.assertRaises(FileExistsError):
            check_super.verify(self.raw, True)
        self.assertEqual(self.output.read_bytes(), b'keep')

    def test_corruption_inside_and_outside_partitions(self):
        for offset, error in [(0, 'full super'), (512, 'system_a'), (1536, 'full super'),
                              (2048, 'vendor_a'), (-1, 'full super')]:
            with self.subTest(offset=offset):
                data = bytearray(self.data)
                data[offset] ^= 1
                self.raw.write_bytes(data)
                with self.assertRaisesRegex(ValueError, error):
                    check_super.verify(self.raw, True)
                self.assertEqual(list(self.output.parent.iterdir()), [])

    def test_sector_shift(self):
        wrong = ('system_a', 2, *self.parts[0][2:])
        with mock.patch.object(check_super, 'PARTITIONS', (wrong, self.parts[1])):
            with self.assertRaisesRegex(ValueError, 'system_a'):
                check_super.verify(self.raw)

    def test_bad_input(self):
        for data in (self.data[:-1], self.data + b'x'):
            self.raw.write_bytes(data)
            with self.assertRaisesRegex(ValueError, 'size'):
                check_super.verify(self.raw, True)
        link = self.root / 'link'
        link.symlink_to(self.raw)
        with self.assertRaisesRegex(ValueError, 'regular'):
            check_super.verify(link, True)
        self.assertFalse(self.output.exists())


class ReleaseTests(unittest.TestCase):
    def test_patch(self):
        with tempfile.TemporaryDirectory() as d:
            first, second = Path(d)/'a', Path(d)/'b'
            patch(first)
            patch(second)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            with tarfile.open(first) as tar:
                names = [name for name in tar.getnames() if name.endswith('.webp')]
                self.assertEqual(names, sorted(release.WALLPAPERS))
                self.assertEqual(len(names), 10)
                for name in names:
                    data = tar.extractfile(name).read()
                    self.assertEqual(data[8:16], b'WEBPVP8 ')
                    self.assertEqual(int.from_bytes(data[16:20], 'little') + 20, len(data))
                    self.assertEqual(data[26:30], (1254).to_bytes(2, 'little') * 2)
        for name in FILES:
            self.assertIn(Path(name).suffix, {'.py', '.md', '.sh', '.txt', '.sha256', ''})
        self.assertIn('stock/check_super.py', FILES)
        self.assertIn('docs/ota.md', FILES)
        self.assertEqual((ROOT/'vendor2/check.sha256').read_text().split(), [SUMS[VENDOR], VENDOR])

    def test_reject_changed_album(self):
        import shutil
        from unittest.mock import patch as mock

        with tempfile.TemporaryDirectory() as d, mock.object(release, 'ROOT', Path(d)):
            album = Path(d) / release.ALBUM
            shutil.copytree(ROOT / release.ALBUM, album)
            extra = album / '.private'
            extra.touch()
            with self.assertRaisesRegex(ValueError, 'album contents'):
                list(release.wallpapers())
            extra.unlink()
            image = next(album.iterdir())
            image.write_bytes(b'changed')
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                list(release.wallpapers())
            image.unlink()
            with self.assertRaisesRegex(ValueError, 'album contents'):
                list(release.wallpapers())
            image.symlink_to(ROOT / release.ALBUM / image.name)
            with self.assertRaisesRegex(ValueError, image.name):
                list(release.wallpapers())

    def test_only_install_includes_wallpapers(self):
        import json
        import shutil
        from unittest.mock import patch as mock

        with tempfile.TemporaryDirectory() as d, mock.object(release, 'ROOT', Path(d)):
            root = Path(d)
            shutil.copytree(ROOT / release.ALBUM, root / release.ALBUM)
            for name in [*release.LAYOUT, 'docs/install.md']:
                path = root / name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(b'fixture')
            self.enterContext(mock.object(release, 'build'))
            self.enterContext(mock.object(release, 'check'))
            self.enterContext(mock.object(release, 'verify_factory'))
            self.enterContext(mock.object(release.shutil, 'disk_usage')).return_value.free = 10**10
            self.enterContext(mock.object(release.shutil, 'which', return_value='e2fsck'))
            self.enterContext(mock.object(release.subprocess, 'run'))
            kit = root / 'kit'
            release.generate('kits', kit)
            self.assertEqual(json.loads((kit / 'manifest.json').read_text())['wallpapers'],
                             release.WALLPAPERS)
            self.assertFalse((kit / 'restore' / 'Pictures').exists())
            lines = (kit / 'install/SHA256SUMS').read_text().splitlines()
            for name, checksum in release.WALLPAPERS.items():
                self.assertIn(f'{checksum}  {name}', lines)
                self.assertEqual((kit / 'install' / name).read_bytes(), (ROOT / name).read_bytes())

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


@unittest.skipUnless((ROOT / 'AGENTS.md').is_file(),
                     'Упаковщик Google доступен только в полном репозитории')
class GoogleKitTests(unittest.TestCase):
    def setUp(self):
        from tools import google_kit

        self.kit = google_kit
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.root = folder / 'sources'
        self.target = folder / 'kit.zip'
        self.inputs = {}

        def fixture(member, source, data):
            path = self.inputs[member] = self.root / source
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            return hashlib.sha256(data).hexdigest()

        images = {}
        for name, source in [('system', 'private-mindthegapps/T1D1-20270102/system.img'),
                             ('boot', 'magisk-boot.img'),
                             ('vendor_boot', 'vendor2/vendor_boot.img')]:
            data = name.encode()
            member = f'images/{name}.img'
            images[member] = (source, len(data), fixture(member, source, data))
        wallpapers = {}
        for i in range(10):
            member = f'Pictures/T1D1-Cosmos/{i:02}.webp'
            wallpapers[member] = fixture(member, member, bytes([i]))
        self.enterContext(mock.patch.multiple(google_kit, IMAGES=images, WALLPAPERS=wallpapers))

    def test_self_contained_after_removing_inputs(self):
        import json
        import shutil

        expected = {name: path.read_bytes() for name, path in self.inputs.items()}
        self.kit.create(self.root, self.target)
        shutil.rmtree(self.root)
        self.kit.verify(self.target)
        subprocess.run([sys.executable, '-I', self.target, 'check'], check=True,
                       capture_output=True, cwd=self.target.parent)
        with zipfile.ZipFile(self.target) as archive:
            parts = json.loads(archive.read('manifest.json'))['partitions']
            self.assertEqual(set(parts), {'boot_a', 'vendor_boot_a', 'system_a'})
            for part, info in parts.items():
                filename = 'images/' + part[:-2] + '.img'
                self.assertEqual(info['file'], filename)
                self.assertEqual(info['sha256'], hashlib.sha256(expected[filename]).hexdigest())
                self.assertEqual(info['bytes'], len(expected[filename]))
            for name, data in expected.items():
                self.assertEqual(archive.read(name), data)

    def test_reject_linked_input_directory(self):
        path = self.inputs['images/system.img'].parent
        moved = path.rename(self.root / 'moved')
        path.symlink_to(moved, target_is_directory=True)
        with self.assertRaises((ValueError, OSError)):
            self.kit.create(self.root, self.target)
        self.assertFalse(self.target.exists())

    def test_reject_substituted_inputs(self):
        for member in self.inputs:
            with self.subTest(member=member):
                path = self.inputs[member]
                data = path.read_bytes()
                path.write_bytes(bytes([data[0] ^ 1]) + data[1:])
                with self.assertRaises((ValueError, OSError)):
                    self.kit.create(self.root, self.target)
                self.assertFalse(self.target.exists())
                path.write_bytes(data)

    def test_reject_linked_system(self):
        path = self.inputs['images/system.img']
        saved = path.rename(self.root / 'saved.img')
        path.symlink_to(saved)
        with self.assertRaises((ValueError, OSError)):
            self.kit.create(self.root, self.target)
        self.assertFalse(self.target.exists())

    def test_no_overwrite(self):
        self.target.write_bytes(b'keep')
        with self.assertRaises((ValueError, OSError)):
            self.kit.create(self.root, self.target)
        self.assertEqual(self.target.read_bytes(), b'keep')

    def test_reject_duplicate_system(self):
        self.kit.create(self.root, self.target)
        with zipfile.ZipFile(self.target, 'a') as archive, self.assertWarns(UserWarning):
            archive.writestr('images/system.img', b'system')
        with self.assertRaises(ValueError):
            self.kit.verify(self.target)

    def test_reject_incomplete_extended_or_changed_archive(self):
        from copy import copy

        self.kit.create(self.root, self.target)
        changed = self.target.with_name('changed.zip')
        with zipfile.ZipFile(self.target) as original:
            for mode in ('missing', 'extra', 'replaced'):
                with self.subTest(mode=mode):
                    with zipfile.ZipFile(changed, 'w') as archive:
                        for item in original.infolist():
                            data = original.read(item)
                            if item.filename == 'images/system.img':
                                if mode == 'missing':
                                    continue
                                if mode == 'replaced':
                                    data = data.upper()
                            archive.writestr(copy(item), data)
                        if mode == 'extra':
                            archive.writestr('payload.bin', b'unexpected')
                    with self.assertRaises((ValueError, OSError)):
                        self.kit.verify(changed)

@unittest.skipUnless((ROOT / 'AGENTS.md').is_file(),
                     'Профиль microG доступен в полном репозитории')
class MicroGKitTests(GoogleKitTests):
    def setUp(self):
        super().setUp()
        from tools import google_kit, microg_kit
        images = dict(google_kit.IMAGES)
        components = {}
        for name in microg_kit.COMPONENTS:
            path = self.inputs[name] = self.root / name
            path.parent.mkdir(exist_ok=True)
            data = name.encode()
            path.write_bytes(data)
            components[name] = name, len(data), hashlib.sha256(data).hexdigest()
        self.enterContext(mock.patch.multiple(microg_kit, IMAGES=images, COMPONENTS=components,
                                              WALLPAPERS=google_kit.WALLPAPERS))
        self.kit = microg_kit

    def test_profile_and_reproducibility(self):
        import json

        self.kit.create(self.root, self.target)
        repeat = self.target.with_name('again.zip')
        self.kit.create(self.root, repeat)
        self.assertEqual(self.target.read_bytes(), repeat.read_bytes())
        with zipfile.ZipFile(repeat) as archive:
            manifest = json.loads(archive.read('manifest.json'))
            self.assertEqual(manifest['profile'], 'microG')
            self.assertEqual(manifest['kit_revision'], 'R2')
            self.assertIn(self.kit.NAME, archive.read('INSTALL.md').decode())
            self.assertIn('R2', archive.read('RELEASE.md').decode())
            self.assertFalse(manifest['ota'])
            self.assertIn('RELEASE.md', archive.namelist())
            self.assertIn('INSTALL.md', archive.namelist())
            self.assertEqual(set(manifest['packages']), {
                'com.google.android.gms', 'com.android.vending', 'com.topjohnwu.magisk',
                'me.phh.treble.app'})

    def test_reject_rehashed_google_system(self):
        # Имитируем архив с пересчитанными манифестом, программой и суммами.
        name = 'images/system.img'
        data = b'google'
        source, size, _ = self.kit.IMAGES[name]
        self.assertEqual(len(data), size)
        self.inputs[name].write_bytes(data)
        with mock.patch.dict(self.kit.IMAGES, {
                name: (source, size, hashlib.sha256(data).hexdigest())}):
            self.kit.create(self.root, self.target)
        with self.assertRaises(ValueError):
            self.kit.verify(self.target)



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
        self.assertEqual(report['wallpapers'], release.WALLPAPERS)
        self.assertEqual(len(lines), 13)
        for name, checksum in release.WALLPAPERS.items():
            self.assertIn(f'{checksum}  {name}', lines)
        for line in lines:
            checksum, name = line.split()
            self.assertEqual(sha256((self.target / name).read_bytes()).hexdigest(), checksum)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            self.kit.prepare(self.root, self.target)

    def refresh_checksums(self):
        (self.target / 'SHA256SUMS').unlink()
        release.sums(self.target, release.WALLPAPERS)

    def test_pair_recheck_uses_archives_and_recreates_inventory(self):
        self.kit.prepare(self.root, self.target)
        self.base.unlink()
        self.archive.unlink()
        self.inventory.side_effect = [[('browser',), ('home',)], [('store',), ('home',)]]
        self.kit.verify_pair(self.target)
        self.inventory.side_effect = [[('browser',)], [('store',)]]
        with self.assertRaisesRegex(ValueError, 'manifest'):
            self.kit.verify_pair(self.target)

    def test_pair_rejects_replaced_contents_with_new_checksums(self):
        import gzip

        self.kit.prepare(self.root, self.target)
        for name, value, error in [
                (self.kit.ARCHIVE, gzip.compress(b'bad'), 'archive'),
                (self.kit.RESTORE, gzip.compress(b'bad'), 'MIN-RU: wrong SHA'),
                (self.kit.RESTORE, gzip.compress(b'old') + gzip.compress(b'x'), 'wrong size'),
                (next(iter(release.WALLPAPERS)), b'wrong', 'wallpaper'),
                ('manifest.json', b'{}', 'manifest')]:
            with self.subTest(name=name, error=error):
                path = self.target / name
                original = path.read_bytes()
                path.write_bytes(value)
                self.refresh_checksums()
                self.inventory.side_effect = [[('browser',)], [('store',)]]
                with self.assertRaisesRegex(ValueError, error):
                    self.kit.verify_pair(self.target)
                path.write_bytes(original)

    def test_pair_rejects_links_extra_files_and_missing_sums(self):
        self.kit.prepare(self.root, self.target)
        album = self.target / release.ALBUM
        extra = album / 'unexpected.webp'
        extra.touch()
        with self.assertRaisesRegex(ValueError, 'contents'):
            self.kit.verify_pair(self.target)
        extra.unlink()
        album.rename(self.root / 'saved')
        album.symlink_to(self.root / 'saved')
        with self.assertRaisesRegex(ValueError, 'contents'):
            self.kit.verify_pair(self.target)
        album.unlink()
        (self.root / 'saved').rename(album)
        sums = self.target / 'SHA256SUMS'
        sums.write_bytes(b'')
        with self.assertRaisesRegex(ValueError, 'checksums'):
            self.kit.verify_pair(self.target)
        sums.unlink()
        with self.assertRaisesRegex(ValueError, 'contents'):
            self.kit.verify_pair(self.target)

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
