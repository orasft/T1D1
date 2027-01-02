"""Один автономный приватный ZIP T1D1 с Google Play. Только для ПК."""
import argparse
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import kit_builder
from tools.release import BOOT, LAYOUT, SUMS, VENDOR, WALLPAPERS
from tools.vanilla import BENCH_BOOT, BENCH_SHA256
from vendor2.build import digest, require

NAME = 'T1D1-LineageOS21-Google-20270102-PC.zip'
IMAGES = {
    'images/boot.img': (BENCH_BOOT, LAYOUT[BOOT][0], BENCH_SHA256),
    'images/vendor_boot.img': (VENDOR, LAYOUT[VENDOR][0], SUMS[VENDOR]),
    'images/system.img': ('private-mindthegapps/T1D1-20270102/system.img', 2726297600,
                          'c09666041f5ca332f09cb6701c090277f128637c3c342bf2422a5270fab9f2aa'),
}


def profile():
    return dict(images=IMAGES, wallpapers=WALLPAPERS,
                system='LineageOS 21 arm64_bvN 20261220 + MindTheGapps 14 ARM64',
                documents={'INSTALL.md': 'google-kit.md'}, metadata={})


def verify(path):
    kit_builder.verify(path, profile())


def create(root, output):
    kit_builder.create(root, output, profile())


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='повторно проверить готовый ZIP')
    args = parser.parse_args()
    folder = ROOT / 'private-mindthegapps'
    require(folder.is_dir() and not folder.is_symlink(), 'Нет приватного каталога')
    target = folder / NAME
    if args.check:
        require(target.is_file() and not target.is_symlink(), 'Нет готового ZIP')
        verify(target)
    else:
        create(ROOT, target)
    print(digest(target), target.name)
