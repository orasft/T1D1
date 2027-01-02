"""Один автономный приватный ZIP T1D1 с microG. Только для ПК."""
import argparse
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import kit_builder
from minimal.microg import APKS, TARGET_MIB
from tools.release import BOOT, LAYOUT, SUMS, VENDOR, WALLPAPERS
from tools.vanilla import BENCH_BOOT, BENCH_SHA256
from vendor2.build import digest, require

NAME = 'T1D1-LineageOS21-microG-20270102-R2-PC.zip'
IMAGES = {
    'images/boot.img': (BENCH_BOOT, LAYOUT[BOOT][0], BENCH_SHA256),
    'images/vendor_boot.img': (VENDOR, LAYOUT[VENDOR][0], SUMS[VENDOR]),
    'images/system.img': ('private-microg/system-r2.img', TARGET_MIB * 1024**2,
                          'cd0d62d05e7d546786ede6f7ce37545ba05bed233c212ef74f0c4127c9033d9b'),
}


COMPONENTS = {
    'components/MMRL.apk': ('private-microg/MMRL.apk', 5351694,
                            'd5447877c1ebe7f0b01fe54e49f5a004563fee9d34821a94758e4f9325e28aab'),
    'components/LSPosed.zip': ('private-microg/LSPosed.zip', 6155062,
                              '1851c6e7a7decdb08620ee51377c2afc7051facfcd9a31d385bc7f8097190d31'),
}


def profile():
    packages = {name: dict(path=path, sha256=sha, certificate_sha256=signer)
                for path, (name, signer, sha) in APKS.items()}
    return dict(images=IMAGES, wallpapers=WALLPAPERS, components=COMPONENTS,
                system='LineageOS 21 arm64_bvN 20261220 + microG 0.3.19.252432',
                documents={'INSTALL.md': 'microg-kit.md', 'RELEASE.md': 'microg-notes.md'},
                metadata=dict(profile='microG', kit_revision='R2', locale='ru-RU', magisk='31.1',
                              bootloader='unlocked', avb=['vendor', 'odm', 'vendor_dlkm'],
                              packages=packages))


def verify(path):
    kit_builder.verify(path, profile())


def create(root, output):
    kit_builder.create(root, output, profile())


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='повторно проверить готовый ZIP')
    args = parser.parse_args()
    folder = ROOT / 'private-microg'
    require(folder.is_dir() and not folder.is_symlink(), 'Нет приватного каталога')
    target = folder / NAME
    if args.check:
        require(target.is_file() and not target.is_symlink(), 'Нет готового ZIP')
        verify(target)
    else:
        create(ROOT, target)
    print(digest(target), target.name)
