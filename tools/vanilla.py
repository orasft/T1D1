"""Prepare or verify private comparison and return kits. No device I/O."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from stock import check_super
from tools.gsi_inventory import PROFILES, inventory
from tools.release import (ALBUM, BOOT, EXPECTED_FACTORY, FACTORY, SUPER, VENDOR,
                           WALLPAPERS, check, copy_wallpapers, sums)
from vendor2.build import digest, require

ARCHIVE = 'lineage-21.0-20261220-UNOFFICIAL-arm64_bvN.img.gz'
ARCHIVE_SHA256 = '466edaa14aa87b7187839ced6d656ab945e2a3ba3a9ad317eb167589889e26f1'
BASE = 'minimal/MIN-RU-system.img'
RESTORE = 'MIN-RU-system.img.gz'
BENCH_BOOT = 'magisk-boot.img'
BENCH_SHA256 = '58a6835dd0f4bdb3b6ca17d12b68e5be5121b82cb205692651cc09a285592f16'
STOCK_FILES = {Path(key).name: key for key in (BOOT, FACTORY, SUPER)}
RETURN_FILES = {
    'boot-stock.img': BOOT,
    'boot-min-ru-magisk.img': BENCH_BOOT,
    'vendor_boot.img': VENDOR,
    RESTORE: 'private-vanilla/' + RESTORE,
}
SIZES = {'bvN': 2551263232, 'MIN-RU': 3155009536}


def verify_image(path, profile):
    require(path.stat().st_size == SIZES[profile], f'{profile}: wrong size')
    require(digest(path) == PROFILES[profile], f'{profile}: wrong SHA-256')
    subprocess.run(['e2fsck', '-fn', path], check=True)


def compress_restore(image, dest):
    with image.open('rb') as src, dest.open('xb') as out:
        with gzip.GzipFile(filename='', mode='wb', fileobj=out, mtime=0, compresslevel=1) as gz:
            shutil.copyfileobj(src, gz, 1024 * 1024)
    with gzip.open(dest, 'rb') as stream:
        actual = hashlib.file_digest(stream, 'sha256').hexdigest()
    require(actual == PROFILES['MIN-RU'], 'restore: wrong SHA-256')


def package_diff(before, after):
    return {'added': sorted(after - before), 'removed': sorted(before - after),
            'common_count': len(before & after)}


def manifest(folder, before, after):
    candidate, restore = folder / ARCHIVE, folder / RESTORE
    report = {
        'wallpapers': WALLPAPERS,
        'factory': EXPECTED_FACTORY, 'partition': 'system_a',
        'status': 'comparison only, incompatible platform signatures, no flash or wipe',
        'unchanged': ['boot_a', 'vendor_boot_a', 'vendor_a', 'odm_a', 'vendor_dlkm_a'],
        'images': {profile: {'file': file.name, 'compressed_bytes': file.stat().st_size,
                             'bytes': SIZES[profile], 'sha256': PROFILES[profile]}
                   for profile, file in [('bvN', candidate), ('MIN-RU', restore)]},
        'system_apk_packages': package_diff(before, after),
    }
    return (json.dumps(report, indent=2, sort_keys=True) + '\n').encode()


def inspect_archive(archive, profile):
    with tempfile.TemporaryDirectory(dir=archive.parent.parent) as work:
        raw = Path(work) / 'system.img'
        remaining = SIZES[profile]
        with gzip.open(archive, 'rb') as src, raw.open('xb') as dest:
            while chunk := src.read(min(remaining + 1, 1024 * 1024)):
                remaining -= len(chunk)
                require(remaining >= 0, f'{profile}: wrong size')
                dest.write(chunk)
        verify_image(raw, profile)
        return {row[0] for row in inventory(raw)}


def verify_pair(folder):
    files = sorted([ARCHIVE, RESTORE, 'manifest.json']) + sorted(WALLPAPERS)
    for directory, names in [
        (folder, {ARCHIVE, RESTORE, 'manifest.json', 'SHA256SUMS', ALBUM.parent.name}),
        (folder / ALBUM.parent, {ALBUM.name}),
        (folder / ALBUM, {Path(name).name for name in WALLPAPERS}),
    ]:
        require(directory.is_dir() and not directory.is_symlink()
                and {p.name for p in directory.iterdir()} == names, 'unexpected comparison contents')
    for name in [*files, 'SHA256SUMS']:
        path = folder / name
        require(path.is_file() and not path.is_symlink(), f'invalid file: {name}')
    checksums = []
    for name in files:
        actual = digest(folder / name)
        if name == ARCHIVE:
            require(actual == ARCHIVE_SHA256, 'archive: wrong SHA-256')
        if name in WALLPAPERS:
            require(actual == WALLPAPERS[name], 'wallpaper: wrong SHA-256')
        checksums.append(f'{actual}  {name}\n')
    require((folder / 'SHA256SUMS').read_bytes() == ''.join(checksums).encode(),
            'invalid comparison checksums')
    after = inspect_archive(folder / ARCHIVE, 'bvN')
    before = inspect_archive(folder / RESTORE, 'MIN-RU')
    require(before and after, 'empty APK inventory')
    require((folder / 'manifest.json').read_bytes() == manifest(folder, before, after),
            'incorrect comparison manifest')


def prepare(root, target):
    require(not target.exists() and not target.is_symlink(), 'kit already exists')
    for name in (ARCHIVE, BASE, BOOT, VENDOR):
        path = root / name
        require(path.is_file() and not path.is_symlink(), f'invalid input: {name}')
    for name in (BOOT, VENDOR):
        check(root / name, name)
    base = root / BASE
    verify_image(base, 'MIN-RU')
    with tempfile.TemporaryDirectory(dir=target.parent) as stage:
        out = Path(stage) / 'kit'
        out.mkdir(mode=0o700)
        candidate = out / ARCHIVE
        shutil.copyfile(root / ARCHIVE, candidate)
        require(digest(candidate) == ARCHIVE_SHA256, 'archive: wrong SHA-256')
        after = inspect_archive(candidate, 'bvN')
        before = {row[0] for row in inventory(base)}
        require(before and after, 'empty APK inventory')
        restore = out / RESTORE
        compress_restore(base, restore)
        copy_wallpapers(out)
        (out / 'manifest.json').write_bytes(manifest(out, before, after))
        sums(out, WALLPAPERS)
        require(not target.exists() and not target.is_symlink(), 'kit already exists')
        out.rename(target)


def verify_return(folder, *, stock=False):
    """Check the stand snapshot independently of the kit's own checksums."""
    files = STOCK_FILES if stock else RETURN_FILES
    require(folder.is_dir() and not folder.is_symlink(), 'invalid return directory')
    require({p.name for p in folder.iterdir()} == set(files) | {'SHA256SUMS'},
            'unexpected return kit contents')
    for path in folder.iterdir():
        require(path.is_file() and not path.is_symlink(), f'invalid file: {path.name}')
    expected = []
    for name, source in sorted(files.items()):
        path = folder / name
        if source == BENCH_BOOT:
            require(digest(path) == BENCH_SHA256, 'bench boot: wrong SHA-256')
        elif name == RESTORE:
            with gzip.open(path, 'rb') as stream:
                actual = hashlib.file_digest(stream, 'sha256').hexdigest()
                require(stream.tell() == SIZES['MIN-RU'], 'MIN-RU: wrong size')
            require(actual == PROFILES['MIN-RU'], 'MIN-RU: wrong SHA-256')
        else:
            check(path, source)
        expected.append(f'{digest(path)}  {name}\n')
    require((folder / 'SHA256SUMS').read_bytes() == ''.join(expected).encode(),
            'invalid return checksums')
    if stock:
        with tempfile.TemporaryDirectory(dir=folder.parent) as work:
            raw = Path(work) / 'super.raw'
            subprocess.run(['simg2img', folder / 'super.img', raw], check=True)
            check_super.verify(raw)


def save_return(root, target, *, stock=False):
    files = STOCK_FILES if stock else RETURN_FILES
    require(not target.exists() and not target.is_symlink(), 'return kit already exists')
    with tempfile.TemporaryDirectory(dir=target.parent) as stage:
        out = Path(stage) / 'kit'
        out.mkdir(mode=0o700)
        for name, source in files.items():
            path = root / source
            require(not path.parent.is_symlink() and path.is_file() and not path.is_symlink(),
                    f'invalid input: {source}')
            shutil.copyfile(path, out / name)
        sums(out)
        verify_return(out, stock=stock)
        require(not target.exists() and not target.is_symlink(), 'return kit already exists')
        out.rename(target)


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--save-min-ru', action='store_true', help='save a separate MIN RU return kit')
    modes.add_argument('--check-min-ru', action='store_true', help='verify the existing return kit')
    modes.add_argument('--save-stock', action='store_true', help='save a separate V1.04 return kit')
    modes.add_argument('--check-stock', action='store_true', help='verify the V1.04 kit and raw super')
    modes.add_argument('--check-pair', type=Path, metavar='DIR',
                       help='verify both GSIs, package inventory and wallpapers in DIR')
    args = parser.parse_args()
    target = ROOT / 'private-min-ru'
    if args.check_pair is not None:
        verify_pair(args.check_pair)
        print('Vanilla and MIN RU comparison checks passed. No device or data checks.')
    elif args.save_stock or args.check_stock:
        target = ROOT / 'private-stock'
        if args.save_stock:
            save_return(ROOT, target, stock=True)
        else:
            verify_return(target, stock=True)
        print('V1.04 image and raw super checks passed. Device and user data were not checked.')
    elif args.save_min_ru:
        save_return(ROOT, target)
    elif args.check_min_ru:
        verify_return(target)
        print('MIN RU image checks passed. User data and device state were not checked.')
    else:
        prepare(ROOT, ROOT / 'private-vanilla')
