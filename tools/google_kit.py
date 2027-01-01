"""Один автономный приватный ZIP T1D1 с Google Play. Только для ПК."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import pc_kit
from tools.release import BOOT, FACTORY, LAYOUT, SUMS, SUPER, VENDOR, WALLPAPERS, EXPECTED_FACTORY
from tools.vanilla import BENCH_BOOT, BENCH_SHA256
from vendor2.build import digest, require

NAME = 'T1D1-LineageOS21-Google-20270102-PC.zip'
IMAGES = {
    'images/boot.img': (BENCH_BOOT, LAYOUT[BOOT][0], BENCH_SHA256),
    'images/vendor_boot.img': (VENDOR, LAYOUT[VENDOR][0], SUMS[VENDOR]),
    'images/system.img': ('private-mindthegapps/T1D1-20270102/system.img', 2726297600,
                          'c09666041f5ca332f09cb6701c090277f128637c3c342bf2422a5270fab9f2aa'),
}


def contents(sizes):
    """Проверка опирается на эталоны проекта, включая хеши десяти обоев."""
    expected = {name: (size, sha) for name, (_, size, sha) in IMAGES.items()}
    require(len(WALLPAPERS) == 10, 'Ожидалось десять обоев')
    for name, sha in WALLPAPERS.items():
        require(0 < sizes.get(name, 0) <= 16 * 1024**2, 'Отсутствуют или повреждены обои')
        expected[name] = sizes[name], sha

    partitions = {Path(name).stem + '_a': expected[name] for name in IMAGES}
    stock = {Path(k).name: (LAYOUT[k][0], SUMS[k]) for k in (BOOT, FACTORY, SUPER)}
    manifest = dict(product='T40Air_ROW', revision='T1D1', factory=EXPECTED_FACTORY,
                    system='LineageOS 21 arm64_bvN 20261220 + MindTheGapps 14 ARM64',
                    mode='manual-fastbootd', ota=False, automatic_wipe=False, device_validated=False,
                    partitions={key: dict(file=f'images/{key[:-2]}.img', bytes=size, sha256=sha)
                                for key, (size, sha) in partitions.items()},
                    wallpapers=WALLPAPERS)
    text = {
        'manifest.json': (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode(),
        'INSTALL.md': (ROOT / 'docs/google-kit.md').read_bytes(),
    }

    def record(name):
        expected[name] = len(text[name]), hashlib.sha256(text[name]).hexdigest()

    for name in text:
        record(name)
    text['SHA256SUMS'] = ''.join(f'{sha}  {name}\n' for name, (_, sha) in sorted(expected.items())).encode()
    record('SHA256SUMS')
    launcher = Path(pc_kit.__file__).read_bytes()
    text['__main__.py'] = launcher + f'\nentry_point({expected!r}, {partitions!r}, {stock!r})\n'.encode()
    record('__main__.py')
    return expected, text


def verify(path):
    with zipfile.ZipFile(path) as archive:
        sizes = {item.filename: item.file_size for item in archive.infolist()}
        expected, _ = contents(sizes)
        pc_kit.verify_entries(archive, expected)


def member(name, size):
    info = zipfile.ZipInfo(name, (2027, 1, 2, 0, 0, 0))
    info.external_attr = (stat.S_IFREG | 0o600) << 16
    info.file_size = size
    info.compress_type = zipfile.ZIP_DEFLATED
    return info


def create(root, output):
    require(not output.exists() and not output.is_symlink(), 'ZIP уже существует')
    paths = {name: root / source for name, (source, _, _) in IMAGES.items()}
    paths.update({name: root / name for name in WALLPAPERS})
    sizes = {}
    for name, path in paths.items():
        require(path.resolve() == path and path.is_relative_to(root) and path.is_file(),
                f'Ожидался обычный файл без ссылок для {name}')
        sizes[name] = path.stat().st_size
    expected, text = contents(sizes)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        candidate = Path(tmp) / NAME
        with zipfile.ZipFile(candidate, 'x') as archive:
            for name, data in text.items():
                archive.writestr(member(name, len(data)), data)
            for name, path in paths.items():
                size, sha = expected[name]
                require(sizes[name] == size, f'Неверный размер {name}')
                with path.open('rb') as src, archive.open(member(name, size), 'w') as dest:
                    pc_kit.transfer(src, size, sha, dest)
        verify(candidate)
        os.link(candidate, output)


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
