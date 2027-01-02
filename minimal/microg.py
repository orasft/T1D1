"""Сборка частного образа microG из одной проверенной Vanilla T1D1."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from minimal.mindthegapps import EXT4_BYTES, LABEL, debugfs
from tools.gsi_inventory import PROFILES
from vendor2.build import digest, require

PRIVATE = ROOT / 'private-microg'
CONFIG = ROOT / 'minimal/microg'
TARGET_MIB = 2600
GMS = '/system/priv-app/GmsCore/GmsCore.apk'
COMPANION = '/system/app/MicroGCompanion/MicroGCompanion.apk'
TREBLE = '/system/priv-app/TrebleApp/TrebleApp.apk'
MAGISK = '/system/etc/t1d1/Magisk.apk'
CERT = '9bd06727e62796c0130eb6dab39b73157451582cbd138e86c468acc395d14165'
PLATFORM = 'c8a2e9bccf597c2fb6dc66bee293fc13f2fc47ec77bc6b2b0d52c11f51192ab8'
APKS = {
    GMS: ('com.google.android.gms', CERT,
          '9538d04e2a9dec0d4bc6bf1fdc6f10fa1d538633b5c2bef828f4225ab3fe2390'),
    COMPANION: ('com.android.vending', CERT,
                '8d4cd000ea32321e6a26f5aa81781d38f9a245420a46061122564b7d284fc82e'),
    MAGISK: ('com.topjohnwu.magisk',
             'b4cb83b4dad99f997dbe872f013aa16c14eec41d167021f371f7e1330f273ee6',
             '89cefac0a318afa39fb3880c45c87b036c05bc1ebf02a7a715b7f8d7c26ac6e7'),
    TREBLE: ('me.phh.treble.app', PLATFORM, '4cf039d687b854a3f84e52c861bc82a2419cb14114b9fef4f05acfc7f05982fa'),
}
STK = '/system/app/Stk/oat/arm64/Stk.odex'
STK_SHA256 = '927d147d1d90d5e7ccae2418ce1bae84e15d02afc330ae83832e80d4c76bb2ac'
ENV_TIME = '1798848000'
PROP = '/system/build.prop'
EXT_PROP = '/system/system_ext/etc/build.prop'
DIRS = ('/system/app/MicroGCompanion', '/system/etc/t1d1', '/system/priv-app/GmsCore',
        '/system/priv-app/GmsCore/lib', '/system/priv-app/GmsCore/lib/arm',
        '/system/priv-app/GmsCore/lib/arm64')


def check_apk(path, target):
    package, signer, checksum = APKS[target]
    require(digest(path) == checksum, f'{package} — неверный SHA-256 APK')
    jar = os.environ.get('APKSIGNER_JAR')
    cmd = ['java', '-jar', jar] if jar else ['apksigner']
    output = subprocess.check_output(cmd + ['verify', '--min-sdk-version', '34',
                                     '--max-sdk-version', '34', '--print-certs', path], text=True)
    require(re.findall(r'^Signer #\d+ certificate SHA-256 digest: (\w+)$', output, re.M)
            == [signer], f'{package} — не подтверждён подписант')
    xml = subprocess.check_output(['aapt', 'dump', 'xmltree', path, 'AndroidManifest.xml'],
                                  text=True, errors='replace')
    require(re.findall(r'\bpackage="([^"]+)"', xml) == [package], 'Не тот пакет')
    uid = re.findall(r'android:sharedUserId[^=]*="([^"]+)"', xml)
    require(uid == (['android.uid.system'] if target == TREBLE else []), 'Изменился UID')


def inputs(work):
    files = {
        GMS: ROOT / 'packages/com.google.android.gms-252432038.apk',
        COMPANION: ROOT / 'packages/com.android.vending-85222538.apk',
        MAGISK: ROOT / 'packages/Magisk-v31.1.apk',
        TREBLE: PRIVATE / 'TrebleApp.apk',
        '/system/etc/permissions/privapp-permissions-microg.xml':
            CONFIG / 'privapp-permissions-microg.xml',
        '/system/etc/init/t1d1-magisk.rc': CONFIG / 't1d1-magisk.rc',
        '/system/etc/t1d1/first-start.sh': CONFIG / 'first-start.sh',
    }
    for key in APKS:
        check_apk(files[key], key)
    with zipfile.ZipFile(files[GMS]) as apk:
        for abi, folder in [('arm64-v8a', 'arm64'), ('armeabi-v7a', 'arm')]:
            libs = [n for n in apk.namelist() if re.fullmatch('lib/' + abi + r'/[\w.+-]+\.so', n)]
            require(len(set(libs)) == len(libs) == 6, 'Состав библиотек microG')
            for name in libs:
                path = work / (folder + '-' + Path(name).name)
                path.write_bytes(apk.read(name))
                files[f'/system/priv-app/GmsCore/lib/{folder}/{Path(name).name}'] = path
    return files


def properties(data, primary):
    require(b'ro.adb.secure=0' in data, 'Неизвестный режим ADB')
    data = re.sub(rb'(?m)^ro\.adb\.secure=0$', b'ro.adb.secure=1', data)
    require(set(re.findall(rb'(?m)^ro\.adb\.secure=(.*)$', data)) == {b'1'}, 'Режим ADB')
    if primary:
        require(re.findall(rb'(?m)^ro\.product\.locale=(.*)$', data) == [b'en-US'], 'Язык GSI')
        data = data.replace(b'ro.product.locale=en-US', b'ro.product.locale=ru-RU')
    return data


def reclaim_shared(image, block):
    """После rm вернуть блоку оставшегося владельца до следующей записи."""
    env = {**os.environ, 'LC_ALL': 'C', 'E2FSPROGS_FAKE_TIME': ENV_TIME}
    check = subprocess.run(['e2fsck', '-fn', image], text=True, capture_output=True, env=env)
    if check.returncode:
        # Принимаем только потерю указанного бита, без других запросов исправления.
        lines = check.stdout.splitlines()
        differences = [line.split()[3:] for line in lines if line.startswith('Block bitmap differences:')]
        require(check.returncode == 4 and differences == [[f'+{block}']]
                and check.stdout.count('?') == 1 and 'Fix? no' in lines,
                'Неожиданное состояние ext4 после удаления')
        result = subprocess.run(['e2fsck', '-fy', image], env=env)
        require(result.returncode == 1, 'Не удалось восстановить карту блоков')
        subprocess.run(['e2fsck', '-fn', image], env=env, check=True)


def check_stk(image, work):
    path = work / 'Stk.odex'
    debugfs(image, [f'dump {STK} {path.name}'], cwd=work)
    require(digest(path) == STK_SHA256, 'Изменён Stk.odex')
    path.unlink()


def modify(image, work, files):
    for index, key in enumerate((PROP, EXT_PROP)):
        path = work / f'prop{index}'
        debugfs(image, [f'dump {key} {path.name}'], cwd=work)
        path.write_bytes(properties(path.read_bytes(), key == PROP))
        files[key] = path

    (work / 'label').write_bytes(LABEL)
    commands = [f'set_current_time @{ENV_TIME}']
    for key in (PROP, EXT_PROP, TREBLE):
        commands.append(f'rm {key}')
    for suffix in ('odex', 'vdex'):
        commands.append(f'rm /system/priv-app/TrebleApp/oat/arm64/TrebleApp.{suffix}')
    # В проверенной Vanilla один блок разделяют TrebleApp.odex и Stk.odex.
    check_stk(image, work)
    debugfs(image, commands, write=True, cwd=work)
    reclaim_shared(image, 84379)
    # e2fsck записывает фактическое время в s_lastcheck даже с E2FSPROGS_FAKE_TIME.
    commands = [f'set_current_time @{ENV_TIME}', f'set_super_value lastcheck @{ENV_TIME}']
    for index, key in enumerate([*DIRS, *sorted(files)]):
        if key in DIRS:
            commands.append(f'mkdir {key}')
            mode = '040755'
        else:
            local = work / f'in{index}'
            shutil.copyfile(files[key], local)
            commands.append(f'write {local.name} {key}')
            mode = '0100600' if key == PROP else '0100644'
        commands.extend([f'set_inode_field {key} mode {mode}',
                         f'set_inode_field {key} uid 0', f'set_inode_field {key} gid 0',
                         f'ea_set -f label {key} security.selinux'])
    debugfs(image, commands, write=True, cwd=work)
    check_stk(image, work)
    for key in [*DIRS, *files]:
        mode = '0755' if key in DIRS else '0600' if key == PROP else '0644'
        stat, = debugfs(image, [f'stat {key}'])
        require(re.search(rf'Mode:\s+{mode}\b', stat) and re.search(r'User:\s+0\s+Group:\s+0\b', stat)
                and r'security.selinux (26) = "u:object_r:system_file:s0\000"' in stat,
                f'{key} — метаданные')
        if key in files:
            dest = work / 'readback'
            debugfs(image, [f'dump {key} readback'], cwd=work)
            require(digest(dest) == digest(files[key]), f'{key} — содержимое')
            if key in APKS:
                check_apk(dest, key)
            dest.unlink()


def populate(image, work, files):
    require(digest(image) == PROFILES['bvN'], 'Нужна исходная Vanilla')
    subprocess.run(['e2fsck', '-fn', image], check=True)
    with image.open('r+b') as stream:
        stream.truncate(EXT4_BYTES)
    subprocess.run(['resize2fs', image, f'{TARGET_MIB}M'], check=True,
                   env={**os.environ, 'E2FSPROGS_FAKE_TIME': ENV_TIME})
    modify(image, work, files)
    subprocess.run(['e2fsck', '-fn', image], check=True)
    require(image.stat().st_size == TARGET_MIB * 1024**2, 'Размер system.img')


def build(source, out):
    require(not out.exists() and not out.is_symlink(), 'Файл результата уже существует')
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        work = Path(tmp).resolve()
        files = inputs(work)
        image = work / 'system.img'
        shutil.copyfile(source, image)
        populate(image, work, files)
        checksum = digest(image)
        os.link(image, out)
        print(checksum, out.name)


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('vanilla', type=Path)
    require(PRIVATE.is_dir() and not PRIVATE.is_symlink(), 'Нет каталога private-microg')
    build(parser.parse_args().vanilla, PRIVATE / 'system-r2.img')
