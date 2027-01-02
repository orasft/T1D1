"""Сборка автономных приватных ZIP с раздельными эталонами профилей."""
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
from tools.release import BOOT, FACTORY, LAYOUT, SUMS, SUPER, EXPECTED_FACTORY
from vendor2.build import require


def contents(sizes, images, wallpapers, system, documents, metadata, components=None):
    """Проверка опирается на эталоны проекта, включая хеши десяти обоев."""
    expected = {name: (size, sha) for name, (_, size, sha) in images.items()}
    require(len(wallpapers) == 10, 'Ожидалось десять обоев')
    for name, sha in wallpapers.items():
        require(0 < sizes.get(name, 0) <= 16 * 1024**2, 'Отсутствуют или повреждены обои')
        expected[name] = sizes[name], sha

    if components:
        metadata = {**metadata, 'components': {}}
        for name, (_, size, sha) in components.items():
            require(name.startswith('components/') and name not in expected, 'Путь компонента')
            expected[name] = size, sha
            metadata['components'][name] = dict(bytes=size, sha256=sha)
    partitions = {Path(name).stem + '_a': expected[name] for name in images}
    stock = {Path(k).name: (LAYOUT[k][0], SUMS[k]) for k in (BOOT, FACTORY, SUPER)}
    manifest = dict(product='T40Air_ROW', revision='T1D1', factory=EXPECTED_FACTORY,
                    system=system,
                    mode='manual-fastbootd', ota=False, automatic_wipe=False, device_validated=False,
                    partitions={key: dict(file=f'images/{key[:-2]}.img', bytes=size, sha256=sha)
                                for key, (size, sha) in partitions.items()},
                    wallpapers=wallpapers, **metadata)
    text = {
        'manifest.json': (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode(),
        **{key: (ROOT / 'docs' / path).read_bytes() for key, path in documents.items()},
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


def verify(path, profile):
    with zipfile.ZipFile(path) as archive:
        sizes = {item.filename: item.file_size for item in archive.infolist()}
        expected, _ = contents(sizes, **profile)
        pc_kit.verify_entries(archive, expected)


def member(name, size):
    info = zipfile.ZipInfo(name, (2027, 1, 2, 0, 0, 0))
    info.external_attr = (stat.S_IFREG | 0o600) << 16
    info.file_size = size
    info.compress_type = zipfile.ZIP_DEFLATED
    return info


def create(root, output, profile):
    images, wallpapers = profile['images'], profile['wallpapers']
    require(not output.exists() and not output.is_symlink(), 'ZIP уже существует')
    paths = {name: root / source for name, (source, _, _) in images.items()}
    paths.update({name: root / name for name in wallpapers})
    paths.update({name: root / src for name, (src, _, _) in profile.get('components', {}).items()})
    sizes = {}
    for name, path in paths.items():
        require(path.resolve() == path and path.is_relative_to(root) and path.is_file(),
                f'Ожидался обычный файл без ссылок для {name}')
        sizes[name] = path.stat().st_size
    expected, text = contents(sizes, **profile)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        candidate = Path(tmp) / 'candidate.zip'
        with zipfile.ZipFile(candidate, 'x') as archive:
            for name, data in text.items():
                archive.writestr(member(name, len(data)), data)
            for name, path in paths.items():
                size, sha = expected[name]
                require(sizes[name] == size, f'Неверный размер {name}')
                with path.open('rb') as src, archive.open(member(name, size), 'w') as dest:
                    pc_kit.transfer(src, size, sha, dest)
        verify(candidate, profile)
        os.link(candidate, output)
