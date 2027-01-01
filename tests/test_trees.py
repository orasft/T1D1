"""Offline checks for the experimental T1D1 trees."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
VENDOR = Path('vendor/teclast/t1d1')


class TreeTests(unittest.TestCase):
    def test_metadata(self):
        manifest = ET.parse(ROOT / '.repo/local_manifests/t1d1.xml')
        paths = [p.attrib['path'] for p in manifest.findall('project')]
        self.assertCountEqual(paths, [f'{d}/teclast/t1d1' for d in ('device', 'vendor', 'kernel')])
        device = ROOT / 'device/teclast/t1d1'
        self.assertIsInstance(json.loads((device / 'lineage.dependencies').read_text()), list)
        self.assertEqual((ROOT / VENDOR / 'fstab.t1d1').read_bytes(),
                         (ROOT / 'vendor2/fstab').read_bytes())
        board = (device / 'BoardConfig.mk').read_text()
        self.assertIn('TARGET_BOARD_PLATFORM := ums9230', board)
        self.assertNotIn('testkey', board)
        self.assertNotIn('AB_OTA_UPDATER := true', board)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'source tree'
        self.tree = self.root / VENDOR
        self.tree.mkdir(parents=True)
        for script in ('extract-files.sh', 'setup-makefiles.sh'):
            shutil.copyfile(ROOT / VENDOR / script, self.tree / script)
        self.stock = self.root / 'stock files'
        self.files = self.tree / 'proprietary-files.txt'
        self.output = self.tree / 'proprietary'
        self.makefile = self.tree / 'device-vendor.mk'

    def invoke(self, script, *args, success=True):
        result = subprocess.run(['bash', self.tree / script, *args], cwd=self.root,
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode == 0, success, result.stderr)

    def test_private_files(self):
        contents = (ROOT / VENDOR / self.files.name).read_text()
        self.files.write_text(contents)
        paths = [s for s in contents.splitlines() if s and not s.startswith('#')]
        self.assertEqual(len(paths), len(set(paths)))
        for path in paths:
            self.assertRegex(path, r'^(vendor|odm|vendor_dlkm)/[a-zA-Z0-9_@.+/-]+$')
            self.assertNotIn('..', path)
            src = self.stock / path
            src.parent.mkdir(parents=True, exist_ok=True)
            src.write_bytes(b'fixture')
        self.invoke('extract-files.sh', self.stock)
        for path in paths:
            self.assertEqual((self.output / path).read_bytes(), b'fixture')
        self.invoke('setup-makefiles.sh')
        expected = [f'PRODUCT_COPY_FILES += {VENDOR}/proprietary/{p}:{p}'
                    for p in paths if p.endswith(('.xml', '.rc'))]
        self.assertTrue(expected)
        self.assertEqual(self.makefile.read_text().splitlines(), expected)
        self.invoke('extract-files.sh', self.stock, success=False)
        self.invoke('setup-makefiles.sh', success=False)
        self.assertEqual(self.makefile.read_text().splitlines(), expected)

    def test_reject_incomplete_or_external_input(self):
        (self.stock / 'vendor').mkdir(parents=True)
        (self.stock / 'vendor/link').symlink_to(self.files)
        for name in ('vendor/missing', 'vendor/../../outside', 'vendor/link'):
            with self.subTest(name=name):
                self.files.write_text(name + '\n')
                self.invoke('extract-files.sh', self.stock, success=False)
                self.assertFalse(self.output.exists())
