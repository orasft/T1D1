"""Проверка и распаковка приватного ZIP на ПК, без команд устройству."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import zipfile


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_file(path, size, digest):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and info.st_size == size, f'{path.name} — тип или размер')
    with path.open('rb') as stream:
        require(hashlib.file_digest(stream, 'sha256').hexdigest() == digest,
                f'{path.name} — неверная сумма')


def transfer(stream, size, digest, output=None):
    checksum = hashlib.sha256()
    remaining = size
    while chunk := stream.read(1024 * 1024):
        remaining -= len(chunk)
        require(remaining >= 0, 'Превышен размер файла')
        checksum.update(chunk)
        if output is not None:
            output.write(chunk)
    require(remaining == 0 and checksum.hexdigest() == digest, 'Неверный размер или SHA-256')


def verify_entries(archive, expected, folder=None):
    items = archive.infolist()
    require(len(items) == len(expected) and set(archive.namelist()) == set(expected),
            'Неполный комплект, лишний файл или повтор имени')
    for item in items:
        name = item.filename
        size, digest = expected[name]
        require(item.file_size == size and stat.S_ISREG(item.external_attr >> 16)
                and not item.flag_bits & 1 and not Path(name).is_absolute()
                and '..' not in Path(name).parts, 'Недопустимый элемент ZIP')
        with archive.open(item) as src:
            if folder is None:
                transfer(src, size, digest)
            else:
                path = folder / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('xb') as dest:
                    transfer(src, size, digest, dest)


def prepare(archive, expected, output):
    require(not output.exists() and not output.is_symlink(), 'Каталог результата уже существует')
    size = sum(n for n, _ in expected.values())
    require(shutil.disk_usage(output.parent).free > size + 64 * 1024**2, 'Недостаточно места')
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        stage = Path(tmp) / 'ready'
        stage.mkdir()
        verify_entries(archive, expected, stage)
        for name, spec in expected.items():
            check_file(stage / name, *spec)
        subprocess.run(['e2fsck', '-fn', (stage / 'images/system.img').resolve()], check=True)
        require(not output.exists() and not output.is_symlink(), 'Результат появился параллельно')
        stage.rename(output)


def main(files, partitions, stock):
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('check', help='проверить ZIP без распаковки')
    commands.add_parser('prepare', help='распаковать и проверить ext4').add_argument('out', type=Path)
    commands.add_parser('restore-check', help='сверить файлы V1.04').add_argument('folder', type=Path)
    commands.add_parser('readback', help='сверить три полных чтения').add_argument('folder', type=Path)
    one = commands.add_parser('partition', help='сверить чтение одного раздела')
    one.add_argument('name', choices=partitions)
    one.add_argument('file', type=Path)
    args = parser.parse_args()
    if args.command == 'partition':
        check_file(args.file, *partitions[args.name])
    elif args.command in ('restore-check', 'readback'):
        require(args.folder.is_dir() and not args.folder.is_symlink(), 'Нужен обычный каталог')
        checks = stock if args.command == 'restore-check' else {
            name + '.img': spec for name, spec in partitions.items()}
        for name, spec in checks.items():
            check_file(args.folder / name, *spec)
    else:
        with zipfile.ZipFile(sys.argv[0]) as archive:
            if args.command == 'check':
                verify_entries(archive, files)
            else:
                prepare(archive, files, args.out)
    print('Проверка файлов на ПК пройдена. Устройство не проверялось.')


def entry_point(files, partitions, stock):
    """Точка входа внутри ZIP. Сам архив проверяют до запуска программы."""
    try:
        # The launcher is the only file that cannot contain its own hash.
        source = __spec__.loader.get_data(__file__)
        files['__main__.py'] = len(source), hashlib.sha256(source).hexdigest()
        main(files, partitions, stock)
    except (ValueError, OSError, RuntimeError, zipfile.BadZipFile,
            subprocess.CalledProcessError) as err:
        sys.exit(f'Проверка остановлена. {err}')
