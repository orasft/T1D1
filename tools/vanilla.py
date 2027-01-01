"""Prepare a private pair of system images for comparison. No device I/O."""
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.gsi_inventory import PROFILES, inventory
from tools.release import BOOT, EXPECTED_FACTORY, VENDOR, check, sums
from vendor2.build import digest, require

ARCHIVE = 'lineage-21.0-20261220-UNOFFICIAL-arm64_bvN.img.gz'
ARCHIVE_SHA256 = '466edaa14aa87b7187839ced6d656ab945e2a3ba3a9ad317eb167589889e26f1'
BASE = 'minimal/MIN-RU-system.img'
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
        with tempfile.TemporaryDirectory() as work:
            raw = Path(work) / 'system.img'
            with gzip.open(candidate, 'rb') as src, raw.open('xb') as dest:
                shutil.copyfileobj(src, dest, 1024 * 1024)
            verify_image(raw, 'bvN')
            after = {row[0] for row in inventory(raw)}
        before = {row[0] for row in inventory(base)}
        require(before and after, 'empty APK inventory')
        restore = out / 'MIN-RU-system.img.gz'
        compress_restore(base, restore)
        report = {
            'factory': EXPECTED_FACTORY, 'partition': 'system_a',
            'status': 'comparison only, incompatible platform signatures, no flash or wipe',
            'unchanged': ['boot_a', 'vendor_boot_a', 'vendor_a', 'odm_a', 'vendor_dlkm_a'],
            'images': {profile: {'file': file.name, 'compressed_bytes': file.stat().st_size,
                                 'bytes': SIZES[profile], 'sha256': PROFILES[profile]}
                       for profile, file in [('bvN', candidate), ('MIN-RU', restore)]},
            'system_apk_packages': package_diff(before, after),
        }
        (out / 'manifest.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
        sums(out)
        require(not target.exists() and not target.is_symlink(), 'kit already exists')
        out.rename(target)


if __name__ == '__main__':
    prepare(ROOT, ROOT / 'private-vanilla')
