"""Проверки профиля на синтетических входах без доступа к планшету."""
from pathlib import Path
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from minimal import microg


class ProfileTests(unittest.TestCase):
    def test_strict_secure_adb_and_locale(self):
        data = b'ro.product.locale=en-US\nro.adb.secure=0\nro.adb.secure=0\n'
        self.assertEqual(microg.properties(data, True),
                         b'ro.product.locale=ru-RU\nro.adb.secure=1\nro.adb.secure=1\n')
        for bad in (b'', data + b'ro.adb.secure=false\n', data + b'ro.product.locale=fr\n'):
            with self.assertRaises(ValueError):
                microg.properties(bad, True)

    def test_substitute_with_same_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'com.google.android.gms.apk'
            path.write_bytes(b'other apk')
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                microg.check_apk(path, microg.GMS)

    def test_reject_foreign_and_additional_signer(self):
        for target in [microg.GMS, microg.COMPANION]:
            package, signer, checksum = microg.APKS[target]
            for signers in [['0' * 64], [signer, '0' * 64]]:
                info = ''.join(f'Signer #{i} certificate SHA-256 digest: {s}\n'
                               for i, s in enumerate(signers, 1))
                with mock.patch.object(microg, 'digest', return_value=checksum), \
                     mock.patch.object(subprocess, 'check_output', return_value=info), \
                     self.assertRaisesRegex(ValueError, 'подписант'):
                    microg.check_apk(Path(package), target)

    def test_treble_requires_system_uid(self):
        package, signer, checksum = microg.APKS[microg.TREBLE]
        result = [f'Signer #1 certificate SHA-256 digest: {signer}', f'package="{package}"']
        with mock.patch.object(microg, 'digest', return_value=checksum), \
             mock.patch.object(subprocess, 'check_output', side_effect=result), \
             self.assertRaisesRegex(ValueError, 'UID'):
            microg.check_apk(Path('TrebleApp.apk'), microg.TREBLE)

    def test_permissions(self):
        group, = ET.parse(microg.CONFIG / 'privapp-permissions-microg.xml').getroot()
        self.assertEqual(group.get('package'), 'com.google.android.gms')
        names = {node.get('name') for node in group}
        self.assertEqual(len(names), 14)
        self.assertEqual(len(group.findall('permission')), 5)
        self.assertEqual(len(group.findall('deny-permission')), 9)
        self.assertNotIn('android.permission.INSTALL_PACKAGES', names)

    def test_manager_only_during_setup(self):
        source = (microg.CONFIG / 'first-start.sh').read_text()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'Magisk.apk'
            path.write_bytes(b'fixture')
            script = source.replace('/system/etc/t1d1/Magisk.apk', 'Magisk.apk')
            script = script.replace(microg.APKS[microg.MAGISK][2], hashlib.sha256(b'fixture').hexdigest())
            script = script.replace('10679283', '7')
            mock_shell = """
settings() { echo "$provisioned"; }
pm() {
    if [ "$1" = list ]; then printf '%s' "$present"; return; fi
    [ "$*" = "install -R --user 0 -S 7 -" ] || exit 10
    cat
}
"""
            for provisioned, present, output in [('0', '', 'fixture'), ('null', '', 'fixture'),
                                                 ('1', '', ''), ('0', 'package:com.topjohnwu.magisk', '')]:
                result = subprocess.run(['bash', '-c', mock_shell + script], cwd=tmp,
                                        env={'provisioned': provisioned, 'present': present,
                                             'PATH': '/usr/bin:/bin'}, capture_output=True,
                                        text=True, check=True)
                self.assertEqual(result.stdout, output)
            path.write_bytes(b'corrupt')
            result = subprocess.run(['bash', '-c', mock_shell + script], cwd=tmp,
                                    env={'provisioned': '0', 'present': '', 'PATH': '/usr/bin:/bin'},
                                    capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, b'')


@unittest.skipUnless(all(shutil.which(x) for x in ('mke2fs', 'e2fsck', 'debugfs')),
                     'Нужны утилиты e2fsprogs')
class SharedBlocksTests(unittest.TestCase):
    def test_repair_before_adding_files(self):
        with tempfile.TemporaryDirectory() as work:
            def command(*args, expected=0):
                result = subprocess.run(args, cwd=work, capture_output=True, text=True,
                                        env={**os.environ, 'LC_ALL': 'C',
                                             'E2FSPROGS_FAKE_TIME': microg.ENV_TIME})
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                return result.stdout.strip()

            def debug(request, *, write=False):
                flags = ['-w'] if write else []
                return command('debugfs', *flags, '-R', request, 'test.img')

            def check_file():
                self.assertEqual(debug('blocks /keep'), block)
                self.assertIn('marked in use', debug('testb ' + block))
                debug('dump /keep readback')
                self.assertEqual((root / 'readback').read_bytes(), payload)
                (root / 'readback').unlink()

            root = Path(work)
            (root / 'files').mkdir()
            payload = bytes(range(256)) * 16
            for name in ('drop', 'keep'):
                (root / 'files' / name).write_bytes(payload)
            command('mke2fs', '-qt', 'ext4', '-b', '4096', '-O', '^has_journal',
                    '-d', 'files', '-F', 'test.img', '4096')
            block = debug('blocks /drop')
            self.assertTrue(block.isdecimal())
            self.assertNotEqual(block, debug('blocks /keep'))
            debug('feature shared_blocks', write=True)
            debug(f'bmap /keep 0 {block}', write=True)
            # Убрать из карты прежний блок /keep, проверить исходное состояние.
            command('e2fsck', '-fy', 'test.img', expected=1)
            command('e2fsck', '-fn', 'test.img')
            self.assertIn('shared_blocks', debug('stats'))
            self.assertEqual(debug('blocks /drop'), block)
            check_file()

            debug('rm /drop', write=True)
            self.assertIn('not in use', debug('testb ' + block))
            finding = command('e2fsck', '-fn', 'test.img', expected=4)
            self.assertRegex(finding, rf'Block bitmap differences:\s+\+{block}\b')
            with self.assertRaisesRegex(ValueError, 'ext4'):
                microg.reclaim_shared(root / 'test.img', int(block) + 1)
            self.assertIn('not in use', debug('testb ' + block))
            microg.reclaim_shared(root / 'test.img', int(block))
            command('e2fsck', '-fn', 'test.img')
            check_file()

            (root / 'new').write_bytes(b'x' * 4096)
            debug('write new /new', write=True)
            self.assertTrue(debug('blocks /new').isdecimal())
            self.assertNotEqual(block, debug('blocks /new'))
            command('e2fsck', '-fn', 'test.img')
            check_file()
