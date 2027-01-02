"""Подготовить приватное дерево Lineage Recovery 21 для T1D1, без доступа к USB."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from stock import t1d1img, unpack_bootimg
from vendor2.build import FSTAB, digest, make_fstab, require

TEMPLATES = ROOT / 'tools/lineage_recovery'
PRIVATE = ROOT / 'private-recovery'
REVISION = '8d9befac75660d6c62817dc16389c876f73e8f48'
SOURCE_HASH = '18366a157ae608b7bf92194b32eb68b52fd7f5dd75e89cf8efb29d8d5e73071b'
DEVICE = Path('device/teclast/t1d1')
RECOVERY = Path('bootable/recovery')
HARDWARE = 'ums9230_1h10'


def recovery_fstab(stock, first_stage):
    selected = {}
    for line in stock.decode().splitlines():
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        source, mount, kind, _, flags = line.split()
        if mount not in ('/misc', '/boot', '/data'):
            continue
        require(mount not in selected, 'повтор раздела ' + mount)
        name = 'userdata' if mount == '/data' else mount[1:]
        require(source == '/dev/block/by-name/' + name, 'неверный путь ' + mount)
        options = flags.split(',')
        if mount == '/data':
            require(kind == 'f2fs' and 'formattable' in options and
                    'keydirectory=/metadata/vold/metadata_encryption' in options and
                    any(x.startswith('fileencryption=aes-256-xts:aes-256-cts:v2') for x in options),
                    'ожидалось заводское шифрование F2FS')
        else:
            require(kind == 'emmc' and flags == ('slotselect' if mount == '/boot' else 'defaults'),
                    'неверный тип или слот ' + mount)
        selected[mount] = line
    require(len(selected) == 3, 'неполная recovery.fstab')
    return first_stage.rstrip(b'\n') + b'\n' + ('\n'.join(selected.values()) + '\n').encode()


def module_lists(files):
    def names(suffix):
        items = files.get('lib/modules/modules.load' + suffix, b'').decode().splitlines()
        require(items and len(items) == len(set(items)), 'пустой список или повтор модуля')
        for item in items:
            require(re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]*\.ko', item) and
                    files.get('lib/modules/' + item), 'неверное имя или нет модуля')
        return items

    normal, recovery = names(''), names('.recovery')
    require({'lib/modules/' + n for n in recovery} == {n for n in files if n.endswith('.ko')},
            'неполный список модулей recovery')
    return normal, recovery


def ramdisk(path):
    with path.open('rb') as stream:
        require(stream.read(4) == bytes.fromhex('02214c18'), 'ожидался legacy LZ4')
    entries = t1d1img.cpio_read(subprocess.check_output(['lz4', '-dc', path]))
    files = {name: data for _, _, name, data in entries}
    require(len(files) == len(entries), 'повтор имени в cpio')
    return files


def unpack_stock(work):
    sums = {name: sha for sha, name in
            (row.split() for row in (ROOT / 'manifest.sha256').read_text().splitlines() if row)}
    for name, size in [('boot', 67108864), ('vendor_boot', 104857600)]:
        rel = 'stock/' + name + '.img'
        path = ROOT / rel
        require(path.stat().st_size == size and digest(path) == sums[rel], 'ожидался V1.04 ' + name)
    boot = unpack_bootimg.unpack_bootimg(ROOT / 'stock/boot.img', work / 'boot')
    generic = ramdisk(work / 'boot/ramdisk')
    require(boot.header_version == 4 and generic.get('init') and 'system/bin/recovery' not in generic,
            'неизвестный boot')
    vendor = work / 'vendor'
    info = unpack_bootimg.unpack_bootimg(ROOT / 'stock/vendor_boot.img', vendor)
    require(info.header_version == 4 and info.page_size == 4096 and not info.product_name and
            info.vendor_ramdisk_table == [('vendor_ramdisk00', info.vendor_ramdisk_size,
                                           0, 1, '', (0,) * 16)] and not info.vendor_bootconfig_size,
            'ожидался один фрагмент PLATFORM v4')
    files = ramdisk(vendor / 'vendor_ramdisk00')
    for exe in ('recovery', 'minadbd', 'update_engine_sideload', 'snapuserd', 'fastbootd'):
        require(files.get('system/bin/' + exe, b'').startswith(b'\x7fELF'), 'нет ' + exe)
    return info, files


def device_tree(work, target):
    info, files = unpack_stock(work)
    first = make_fstab(files[FSTAB].decode()).encode()
    require(first == (ROOT / 'vendor2/fstab').read_bytes() ==
            (ROOT / 'vendor/teclast/t1d1/fstab.t1d1').read_bytes(), 'расхождение first-stage fstab')
    normal, recovery = module_lists(files)
    require((len(normal), len(recovery)) == (58, 150), 'состав драйверов V1.04')
    target.mkdir(parents=True)
    for name in ('AndroidProducts.mk', 'BoardConfig.mk', 'lineage_t1d1.mk', 'Android.bp'):
        shutil.copyfile(TEMPLATES / name, target / name)
    shutil.copyfile(work / 'boot/kernel', target / 'kernel')
    (target / 'dtb').mkdir()
    shutil.copyfile(work / 'vendor/dtb', target / 'dtb/t1d1.dtb')
    (target / 'modules').mkdir()
    for module in recovery:
        (target / 'modules' / module).write_bytes(files['lib/modules/' + module])
    for name in ('system/lib64/hw/android.hardware.boot@1.0-impl-1.2.so',
                 'system/lib64/vendor.sprd.hardware.boot@1.2.so', 'ueventd.' + HARDWARE + '.rc'):
        (target / Path(name).name).write_bytes(files[name])
    (target / Path(FSTAB).name).write_bytes(first)
    (target / 'recovery.fstab').write_bytes(recovery_fstab(files['system/etc/recovery.fstab'], first))
    require(b'sys.usb.controller=musb-hdrc.0.auto' in files['prop.default'].splitlines() and
            b'setprop sys.usb.configfs 1' in files['init.recovery.common.rc'], 'контроллер USB')
    (target / f'init.recovery.{HARDWARE}.rc').write_text(
        'on init\n    setprop sys.usb.controller musb-hdrc.0.auto\n    setprop sys.usb.configfs 1\n')

    args = ['--header_version', '4']
    for name in ('kernel', 'ramdisk', 'tags', 'dtb'):
        args.extend(['--' + name + '_offset', hex(getattr(info, name + '_load_address'))])
    (target / 'hardware.mk').write_text(
        f'BOARD_KERNEL_CMDLINE := {info.cmdline}\n'
        f'BOARD_MKBOOTIMG_ARGS := {" ".join(args)}\n'
        'BOARD_VENDOR_RAMDISK_KERNEL_MODULES := $(wildcard $(T1D1_PATH)/modules/*.ko)\n'
        f'BOARD_VENDOR_RAMDISK_KERNEL_MODULES_LOAD := {" ".join(normal)}\n'
        f'BOARD_VENDOR_RAMDISK_RECOVERY_KERNEL_MODULES_LOAD := {" ".join(recovery)}\n')
    # Проверить геометрию со штатным ramdisk. Временное тело не получает AVB-футер.
    body = work / 'layout.bin'
    subprocess.run(['mkbootimg', *args, '--pagesize', '4096', '--base', '0',
                    '--vendor_cmdline', info.cmdline, '--dtb', target / 'dtb/t1d1.dtb',
                    '--vendor_ramdisk', work / 'vendor/vendor_ramdisk00', '--vendor_boot', body],
                   check=True)
    with (ROOT / 'stock/vendor_boot.img').open('rb') as image:
        image.seek(-64, 2)
        original_size = t1d1img.FOOTER.unpack(image.read())[3]
        image.seek(0)
        require(body.stat().st_size == original_size and body.read_bytes() == image.read(original_size),
                'mkbootimg не воспроизвёл тело заводского vendor_boot')


def recovery_sources(archive, target):
    require(archive.is_file() and not archive.is_symlink() and digest(archive) == SOURCE_HASH,
            'неверная ревизия исходников Lineage Recovery')
    prefix = 'android_bootable_recovery-' + REVISION + '/'
    with tarfile.open(archive, 'r:gz') as source:
        for entry in source:
            if not entry.isfile():
                continue
            require(entry.name.startswith(prefix), 'неверный корень архива')
            rel = Path(entry.name[len(prefix):])
            require(not rel.is_absolute() and '..' not in rel.parts, 'неверный путь исходника')
            if rel.parts[0] == 'tests':
                continue
            path = target / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            with source.extractfile(entry) as src, path.open('xb') as out:
                shutil.copyfileobj(src, out)
            if entry.mode & 0o111:
                path.chmod(0o700)
    shutil.copyfile(TEMPLATES / 't1d1.h', target / 'install/t1d1.h')
    subprocess.run(['patch', '-p1', '--fuzz=0', '--batch', '-i', TEMPLATES / 'install.patch'],
                   cwd=target, check=True)


def inventory(folder):
    require(folder.is_dir() and not folder.is_symlink(), 'нет дерева или подмена каталога')
    result = {}
    for path in folder.rglob('*'):
        require(not path.is_symlink(), 'посторонняя ссылка')
        if not path.is_dir():
            require(path.is_file(), 'необычный файл')
            result[path.relative_to(folder)] = (digest(path), path.stat().st_mode & 0o111)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    os.umask(0o077)
    require(PRIVATE.is_dir() and not PRIVATE.is_symlink(), 'нужен каталог private-recovery')
    out = PRIVATE / 'lineage-21.0'
    require(args.check or not os.path.lexists(out), 'дерево уже существует, используйте --check')
    with tempfile.TemporaryDirectory(dir=PRIVATE) as tmp:
        work = Path(tmp)
        stage = work / 'tree'
        recovery_sources(PRIVATE / 'recovery.tar.gz', stage / RECOVERY)
        device_tree(work, stage / DEVICE)
        expected = inventory(stage)
        if args.check:
            require(expected == inventory(out), 'дерево отличается от повторной подготовки')
        else:
            require(not os.path.lexists(out), 'каталог уже занят')
            stage.rename(out)
    print(f'Lineage Recovery 21 · T1D1 · {len(expected)} файлов, только исходники и входы сборки')


if __name__ == '__main__':
    main()
