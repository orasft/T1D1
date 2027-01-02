"""Синтетические проверки таблицы разделов и списков модулей recovery."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tools.recovery import TEMPLATES, inventory, module_lists, recovery_fstab, recovery_sources


ROOT = Path(__file__).resolve().parents[1]
FIRST_STAGE = (ROOT / 'vendor2/fstab').read_bytes()
MISC = b'/dev/block/by-name/misc /misc emmc defaults defaults\n'
BOOT = b'/dev/block/by-name/boot /boot emmc defaults slotselect\n'
DATA = (b'/dev/block/by-name/userdata /data f2fs noatime,nosuid,nodev '
        b'wait,check,formattable,fileencryption=aes-256-xts:aes-256-cts:v2,'
        b'keydirectory=/metadata/vold/metadata_encryption,quota\n')
STOCK = MISC + BOOT + DATA
NORMAL = 'lib/modules/modules.load'
RECOVERY = 'lib/modules/modules.load.recovery'
MODULES = {
    NORMAL: b'zeta.ko\nalpha.ko\n',
    RECOVERY: b'alpha.ko\ngamma.ko\nzeta.ko\n',
    'lib/modules/alpha.ko': b'a',
    'lib/modules/gamma.ko': b'g',
    'lib/modules/zeta.ko': b'z',
}


def rows(fstab):
    return [line.split() for line in fstab.splitlines()
            if line.strip() and not line.lstrip().startswith(b'#')]


class RecoveryFstabTests(unittest.TestCase):
    def test_only_required_stock_rows_and_first_stage(self):
        stock = (b'# stock\nproduct /product erofs ro wait,logical\n'
                 b'system_ext /system_ext erofs ro wait,logical\n'
                 b'/dev/block/by-name/cache /cache ext4 defaults wait\n'
                 b'/dev/block/by-name/spl /spl emmc defaults defaults\n'
                 b'system /system erofs ro wait,logical\n'
                 b'/dev/block/by-name/metadata /metadata ext4 defaults wait\n' + STOCK)
        result = recovery_fstab(stock, FIRST_STAGE)
        self.assertIsInstance(result, bytes)
        actual, expected = rows(result), rows(FIRST_STAGE)
        self.assertCountEqual(actual, expected + rows(STOCK))
        self.assertEqual([row for row in actual if row in expected], expected)

    def test_missing_or_duplicate_required_partition(self):
        for row in (MISC, BOOT, DATA):
            for stock in (STOCK.replace(row, b''), STOCK + row):
                with self.subTest(stock=stock), self.assertRaises(ValueError):
                    recovery_fstab(stock, FIRST_STAGE)

    def test_types_and_required_flags(self):
        for original, changed in (
            (b'/misc emmc', b'/misc ext4'),
            (b'/boot emmc', b'/boot ext4'),
            (b'/data f2fs', b'/data ext4'),
            (b'slotselect', b'defaults'),
            (b'formattable,', b''),
            (b'fileencryption=aes-256-xts:aes-256-cts:v2,', b''),
            (b'keydirectory=/metadata/vold/metadata_encryption,', b''),
            (b'keydirectory=/metadata/vold/metadata_encryption,', b'keydirectory=/data/other,'),
        ):
            with self.subTest(original=original, changed=changed), self.assertRaises(ValueError):
                recovery_fstab(STOCK.replace(original, changed), FIRST_STAGE)


class RecoveryModuleTests(unittest.TestCase):
    def test_independent_load_order(self):
        self.assertEqual(module_lists(MODULES.copy()),
                         (['zeta.ko', 'alpha.ko'], ['alpha.ko', 'gamma.ko', 'zeta.ko']))

    def test_missing_or_empty_list(self):
        for key in (NORMAL, RECOVERY):
            files = MODULES.copy()
            del files[key]
            with self.subTest(missing=key), self.assertRaises(ValueError):
                module_lists(files)
            with self.subTest(empty=key), self.assertRaises(ValueError):
                module_lists({**MODULES, key: b''})

    def test_invalid_load_entries(self):
        for key in (NORMAL, RECOVERY):
            for entry in (b'zeta.ko', b'unknown.ko', b'../zeta.ko', b'lib/modules/zeta.ko', b'alpha'):
                with self.subTest(key=key, entry=entry), self.assertRaises(ValueError):
                    module_lists({**MODULES, key: MODULES[key] + entry + b'\n'})

    def test_unlisted_or_missing_module(self):
        with self.assertRaises(ValueError):
            module_lists({**MODULES, 'lib/modules/extra.ko': b'extra'})
        files = MODULES.copy()
        del files['lib/modules/gamma.ko']
        with self.assertRaises(ValueError):
            module_lists(files)


class RecoveryTreeTests(unittest.TestCase):
    def test_bad_source_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            archive = Path(tmp) / 'other.tar.gz'
            archive.write_bytes(b'wrong revision')
            with self.assertRaisesRegex(ValueError, 'ревизия'):
                recovery_sources(archive, Path(tmp) / 'tree')
            self.assertFalse((Path(tmp) / 'tree').exists())

    def test_check_files_permissions_and_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            module = tree / 'module'
            module.write_bytes(b'original')
            expected = inventory(tree)
            module.chmod(0o700)
            self.assertNotEqual(expected, inventory(tree))
            module.chmod(0o600)
            module.write_bytes(b'changed')
            self.assertNotEqual(expected, inventory(tree))
            (tree / 'link').symlink_to(module)
            with self.assertRaises(ValueError):
                inventory(tree)

    def test_single_ramdisk_and_separate_keys(self):
        board = (TEMPLATES / 'BoardConfig.mk').read_text()
        product = (TEMPLATES / 'lineage_t1d1.mk').read_text()
        self.assertIn('BOARD_MOVE_RECOVERY_RESOURCES_TO_VENDOR_BOOT := true', board)
        for option in ('BOARD_INCLUDE_RECOVERY_RAMDISK_IN_VENDOR_BOOT',
                       'BOARD_USES_RECOVERY_AS_BOOT', 'BOARD_RECOVERYIMAGE_PARTITION_SIZE'):
            self.assertNotIn(option, board)
        self.assertIn('BOARD_AVB_ENABLE := true', board)
        self.assertIn('include vendor/teclast/security/t1d1-avb.mk', board)
        self.assertNotIn('testkey', board + product)
        self.assertIn('update_engine_sideload', product)
        self.assertIn('virtual_ab_ota/compression.mk', product)
        self.assertNotIn('AB_OTA_UPDATER := true', board + product)

    @unittest.skipUnless(shutil.which('c++'), 'требуется C++17')
    def test_compiled_sideload_metadata(self):
        code = r'''
#include "t1d1.h"
#include <cassert>
int main() {
    using t1d1::FullPackage;
    std::map<std::string, std::string> valid{{"pre-device","t1d1"},{"ota-type","AB"}};
    assert(FullPackage(valid));
    assert(!FullPackage({}));
    for (auto key : {"pre-build", "pre-build-incremental", "ota-downgrade",
                     "spl-downgrade", "ota-wipe"}) {
        auto other = valid;
        other[key] = "yes";
        assert(!FullPackage(other));
    }
    for (auto type : {"BRICK", "BLOCK", ""})
        assert(!FullPackage({{"pre-device","t1d1"},{"ota-type",type}}));
    for (auto name : {"T40Air_ROW", "surya", "t1d1|other", ""})
        assert(!FullPackage({{"pre-device",name},{"ota-type","AB"}}));
}
'''
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / 'check'
            subprocess.run(['c++', '-std=c++17', '-Wall', '-Werror', '-I', TEMPLATES,
                            '-x', 'c++', '-', '-o', exe], input=code, text=True, check=True)
            subprocess.run([exe], check=True)
