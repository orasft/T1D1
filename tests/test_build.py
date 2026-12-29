from pathlib import Path
import unittest
from vendor2.build import make_fstab

ROOT = Path(__file__).resolve().parents[1]
FSTAB = (ROOT / 'vendor2/fstab').read_text()


class BootTests(unittest.TestCase):
    def test_early_nodes(self):
        for part in ('vbmeta_system', 'vbmeta_product'):
            line = f'/dev/block/by-name/{part} /{part} emmc defaults wait,slotselect,first_stage_mount'
            self.assertEqual(FSTAB.splitlines().count(line), 1)

    def test_vendor_avb(self):
        rows = {r.split()[0]: r for r in FSTAB.splitlines() if r and not r.startswith('#')}
        for part, chain in [('vendor', 'vendor'), ('odm', 'odm'), ('vendor_dlkm', 'system_ext')]:
            flags = rows[part].split()[4].split(',')
            self.assertIn('avb=vbmeta_' + chain, flags)
            self.assertTrue({'logical', 'first_stage_mount', 'slotselect'} <= set(flags))
        self.assertNotIn('product', rows)
        self.assertNotIn('system_ext', rows)

    def test_conversion(self):
        src = ('system /system ext4 ro wait,avb=vbmeta_system,logical,avb_keys=/avb/example,slotselect\n'
               'product /product erofs ro wait,logical\n'
               'system_ext /system_ext erofs ro wait,logical\n'
               'vendor /vendor erofs ro wait,avb=vbmeta_vendor,logical\n')
        rows = make_fstab(src).splitlines()
        self.assertEqual(rows[0], 'system /system ext4 ro wait,logical,slotselect')
        self.assertEqual(rows[1], src.splitlines()[-1])
        self.assertEqual(rows[2:], FSTAB.splitlines()[-2:])

    def test_gsi_ext4(self):
        self.assertTrue(any(line.startswith('system /system ext4 ') and 'first_stage_mount' in line
                            for line in FSTAB.splitlines()))
