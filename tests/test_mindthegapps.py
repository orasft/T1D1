"""Offline MindTheGapps checks with a synthetic ZIP and a tiny ext4 filesystem."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zipfile

from minimal import mindthegapps as mtg


class MindTheGappsTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.archive = self.root / 'input.zip'
        self.src = self.root / 'vanilla.img'
        self.out = self.root / 'system.img'
        with zipfile.ZipFile(self.archive, 'w') as z:
            z.writestr('build.prop', 'arch=arm64\nversion=34\nversion_nice=14.0.0\n')
            for name in mtg.APK:
                z.writestr(name, name)
            for name in mtg.XML:
                z.writestr(name, '<config><item package="com.android.vending"/></config>')
            z.writestr('../outside', 'no')
            z.writestr('system/product/app/extra.apk', 'no')
        self.sha = hashlib.sha256(self.archive.read_bytes()).hexdigest()

    def test_wrong_platform_and_apk(self):
        with zipfile.ZipFile(self.archive, 'w') as z:
            z.writestr('build.prop', 'arch=arm\nversion=34\nversion_nice=14.0.0\n')
        with patch.object(mtg, 'ZIP_SHA256', mtg.digest(self.archive)):
            with self.assertRaisesRegex(ValueError, 'wrong GApps target'):
                mtg.prepare(self.archive, self.root)
        with patch.object(subprocess, 'check_output', side_effect=[
                'Signer #1 certificate SHA-256 digest: ' + '1' * 64, 'package="other"']):
            with self.assertRaisesRegex(ValueError, 'wrong APK'):
                mtg.check_apk(self.src, 'com.android.vending')

    def test_selection(self):
        with patch.object(mtg, 'ZIP_SHA256', self.sha), patch.object(mtg, 'check_apk') as verify:
            files = mtg.prepare(self.archive, self.root)
        self.assertEqual(verify.call_count, 3)
        self.assertEqual(set(files), {'/' + n for n in (*mtg.APK, *mtg.XML)})
        self.assertEqual(set(mtg.APK.values()), {'com.google.android.gms', 'com.android.vending',
                                                 'com.google.android.gsf'})
        self.assertFalse((self.root / 'extra.apk').exists())

    def test_exclude_unrelated_permissions(self):
        data = b'''<config><privapp-permissions package="com.google.android.gms">
        <permission name="keep"/></privapp-permissions><item package="other"/>
        <item service="com.google.android.gms/.Example"/>
        <item service="com.google.android.gms.fake/.Example"/>
        <allow-implicit-broadcast action="keep"/></config>'''
        root = ET.fromstring(mtg.filter_config(data))
        self.assertEqual(len(root), 3)
        self.assertEqual(root[0][0].get('name'), 'keep')
        self.assertEqual(root[1].get('service'), 'com.google.android.gms/.Example')
        with self.assertRaises(ValueError):
            mtg.filter_config(b'<config/>')

    def test_reject_bad_inputs_before_edit(self):
        self.src.write_bytes(b'wrong image')
        with patch.object(mtg, 'debugfs') as edit:
            with self.assertRaisesRegex(ValueError, 'MindTheGapps SHA'):
                mtg.build(self.src, self.archive, self.out)
            with patch.object(mtg, 'ZIP_SHA256', self.sha), patch.object(mtg, 'check_apk'):
                with self.assertRaisesRegex(ValueError, 'Vanilla SHA'):
                    mtg.build(self.src, self.archive, self.out)
            edit.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_reject_existing_output_and_symlink(self):
        self.out.write_bytes(b'saved')
        with self.assertRaisesRegex(ValueError, 'already exists'):
            mtg.build(self.src, self.archive, self.out)
        self.assertEqual(self.out.read_bytes(), b'saved')
        self.out.unlink()
        self.out.symlink_to(self.src)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            mtg.build(self.src, self.archive, self.out)
        self.assertFalse(self.src.exists())

    def test_debugfs_stderr_even_on_success(self):
        result = subprocess.CompletedProcess([], 0, 'debugfs: bad\n', 'debugfs 1.47\nfailed\n')
        with patch.object(subprocess, 'run', return_value=result), self.assertRaises(ValueError):
            mtg.debugfs(self.src, ['bad'])

    def test_check_only_accepts_reference(self):
        self.out.write_bytes(b'wrong size')
        with patch.object(subprocess, 'run') as run:
            with self.assertRaisesRegex(ValueError, 'wrong image size'):
                mtg.check_reference(self.out, self.archive)
            with self.out.open('r+b') as stream:
                stream.truncate(1024**2)
            with patch.object(mtg, 'TARGET_MIB', 1), patch.dict(
                    mtg.PROFILES, bvN=mtg.digest(self.out)):
                with self.assertRaisesRegex(ValueError, 'image SHA-256'):
                    mtg.check_reference(self.out, self.archive)
            run.assert_not_called()

    @unittest.skipUnless(all(shutil.which(x) for x in ('mke2fs', 'e2fsck', 'resize2fs', 'debugfs')),
                         'e2fsprogs required')
    def test_ext4_round_trip(self):
        tree = self.root / 'tree'
        for name in (*mtg.APK, *mtg.XML):
            parent = Path(name).parent
            (tree / (parent.parent if name in mtg.APK else parent)).mkdir(parents=True, exist_ok=True)
        (tree / 'original').write_text('unchanged')
        subprocess.run(['mke2fs', '-q', '-t', 'ext4', '-d', tree, self.src, '16M'], check=True, capture_output=True)
        with self.src.open('ab') as stream:
            stream.write(b'old footer')
        before = mtg.digest(self.src)
        with (patch.object(mtg, 'ZIP_SHA256', self.sha), patch.object(mtg, 'check_apk'),
              patch.dict(mtg.PROFILES, bvN=before), patch.object(mtg, 'EXT4_BYTES', 16 * 1024**2),
              patch.object(mtg, 'TARGET_MIB', 20)):
            checksum = mtg.build(self.src, self.archive, self.out)
            # A pre-existing file beside the reference must never be used for extraction.
            sentinel = self.root / 'readback'
            sentinel.write_bytes(b'saved')
            with patch.dict(mtg.PROFILES, MindTheGapps=checksum):
                self.assertEqual(mtg.check_reference(self.out, self.archive), checksum)
            self.assertEqual(mtg.digest(self.out), checksum)
            self.assertEqual(sentinel.read_bytes(), b'saved')
            self.assertEqual(mtg.digest(self.archive), self.sha)
            # Simulate a bad XML even if its enclosing image were accepted as a reference.
            xml = '/' + mtg.XML[0]
            mtg.debugfs(self.out, [f'set_inode_field {xml} mode 0100600'], write=True)
            with patch.dict(mtg.PROFILES, MindTheGapps=mtg.digest(self.out)):
                with self.assertRaisesRegex(ValueError, 'wrong metadata'):
                    mtg.check_reference(self.out, self.archive)
        self.assertEqual(mtg.digest(self.src), before)
        self.assertEqual(mtg.debugfs(self.out, ['cat /original']), ['unchanged'])
        self.assertEqual(self.out.stat().st_size, 20 * 1024**2)
