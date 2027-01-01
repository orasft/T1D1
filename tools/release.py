"""Generate a public source patch or private image sets. No device I/O."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from vendor2.build import build, digest, require

FILES = """vendor2/build.py vendor2/fstab vendor2/check.sha256
stock/unpack_bootimg.py stock/t1d1img.py docs/Apache-2.0.txt
docs/install.md docs/ota.md docs/working.sha256 docs/audit.md tools/deps.sh
tools/release.py tools/vanilla.py tools/gsi_inventory.py tests/test_build.py tests/test_release.py""".split()
SUMS = {p: h for h, p in (line.split() for line in
        (ROOT / 'docs/working.sha256').read_text().splitlines())}
SYSTEM = 'google/lineage-21.0-20261220-UNOFFICIAL-arm64_bgN-signed.img'
VENDOR = 'vendor2/vendor_boot.img'
FACTORY = 'stock/vendor_boot.img'
BOOT = 'stock/boot.img'
SUPER = 'stock/super.img'
LAYOUT = {
    SYSTEM: (3205677056, 1080, b'\x53\xef'),
    BOOT: (67108864, 0, b'ANDROID!'),
    SUPER: (3450205172, 0, bytes.fromhex('3aff26ed')),
    FACTORY: (104857600, 0, b'VNDRBOOT\x04\0\0\0'),
    VENDOR: (104857600, 0, b'VNDRBOOT\x04\0\0\0'),
}


EXPECTED_FACTORY = 'T40Air_ROW_T1D1_11-05_V1.04_20231122_user'
EXPECTED_DEVICE = 'T1D1'


def check(path, key):
    size, offset, magic = LAYOUT[key]
    require(path.exists(), f'{key}: file not found: {path}')
    require(path.stat().st_size == size,
            f'{key}: incorrect size {path.stat().st_size}, expected {size}')
    with path.open('rb') as f:
        f.seek(offset)
        header = f.read(len(magic))
        require(header == magic, f'{key}: bad header {header.hex()}, expected {magic.hex()}')
        if key == BOOT:
            f.seek(40)
            version = int.from_bytes(f.read(4), 'little')
            require(version == 4, f'{key}: expected boot v4, got v{version}')
    actual = digest(path)
    require(actual == SUMS[key],
            f'{key}: incorrect SHA-256 {actual}, expected {SUMS[key]}')


def verify_factory(path):
    """Verify that the factory image matches T1D1 V1.04 revision."""
    require(path.exists(), f'Factory image not found: {path}')
    check(path, FACTORY)
    with path.open('rb') as f:
        f.seek(0)
        header = f.read(12)
        require(header == b'VNDRBOOT\x04\0\0\0',
                f'Factory: expected vendor_boot v4 header, got {header.hex()}')


def sums(folder):
    lines = [f'{digest(p)}  {p.name}\n' for p in sorted(folder.iterdir()) if p.is_file()]
    (folder / 'SHA256SUMS').write_text(''.join(lines))
    subprocess.run(['sha256sum', '-c', 'SHA256SUMS'], cwd=folder, check=True)


def patch(path):
    with tarfile.open(path, 'w', format=tarfile.USTAR_FORMAT) as tar:
        for name in sorted(FILES):
            src = ROOT / name
            require(src.is_file() and not src.is_symlink(), name)
            data = src.read_bytes()
            data.decode('utf-8')
            require(b'\0' not in data and len(data) < 100000, name)
            info = tarfile.TarInfo(name)
            info.size = len(data)
            with src.open('rb') as stream:
                tar.addfile(info, stream)
    with tarfile.open(path) as tar:
        require(tar.getnames() == sorted(FILES), 'incorrect patch contents')
        for member in tar:
            require(tar.extractfile(member).read() == (ROOT / member.name).read_bytes(),
                    'corrupt patch')


def generate(mode, out):
    require(not out.exists(), f'{out} already exists')
    require(shutil.disk_usage(ROOT).free >= (9 if mode == 'kits' else 2) * 2**30,
            'insufficient free disk space')
    if mode != 'source':
        build()
        check(ROOT / VENDOR, VENDOR)
    if mode == 'kits':
        require(shutil.which('e2fsck'), 'install e2fsprogs and include /usr/sbin in PATH')
        for name in (BOOT, SYSTEM, SUPER):
            check(ROOT / name, name)
        verify_factory(ROOT / FACTORY)
        subprocess.run(['e2fsck', '-fn', ROOT / SYSTEM], check=True)
        for group, files in [('install', [BOOT, VENDOR, SYSTEM]),
                             ('restore', [BOOT, FACTORY, SUPER])]:
            folder = out / group
            folder.mkdir(parents=True)
            for key in files:
                dest = folder / ('system.img' if key == SYSTEM else Path(key).name)
                shutil.copyfile(ROOT / key, dest)
                if key == FACTORY:
                    verify_factory(dest)
                else:
                    check(dest, key)
            sums(folder)
    else:
        out.mkdir()
        patch(out / 'T1D1-patch.tar')
    manifest = dict(device='Teclast T40 Air T1D1', board='ums9230_1h10',
                    soc='Unisoc T616', architecture='arm64', layout='Virtual A/B',
                    factory='T40Air_ROW_T1D1_11-05_V1.04_20231122_user',
                    system='LineageOS 21 Android 14 TrebleDroid ' + Path(SYSTEM).stem,
                    tools={'mkbootimg': '34.0.5-12', 'lz4': '1.10.0-4'},
                    mode=mode, vendor_boot_rebuilt=mode != 'source',
                    expected={k: dict(bytes=v[0], sha256=SUMS[k]) for k, v in LAYOUT.items()})
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2, sort_keys=True) + '\n')
    shutil.copyfile(ROOT / 'docs/install.md', out / 'INSTALL.md')
    sums(out)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['source', 'verified', 'kits'])
    mode = parser.parse_args().mode
    target = ROOT / ('private-kits' if mode == 'kits' else 'dist')
    require(not target.exists(), f'move existing {target.name} before building')
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        result = Path(temp) / 'result'
        generate(mode, result)
        result.rename(target)
