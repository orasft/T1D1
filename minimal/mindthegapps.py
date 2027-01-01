"""Build a private Vanilla + MindTheGapps image or verify the T1D1 reference ext4."""
import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.gsi_inventory import PROFILES
from vendor2.build import digest, require

PRIVATE = ROOT / 'private-mindthegapps'
ZIP = 'MindTheGapps-14.0.0-arm64-20250203_200051.zip'
ZIP_SHA256 = '6e1c3616862ce5b33e2b96074f86ae846eb1351a26a980e1ed140f8a7e7a4fd6'
# Ext4 only, before the original image's hash tree and AVB footer.
EXT4_BYTES = 2510921728
TARGET_MIB = 2600
APK = {
    'system/product/priv-app/GmsCore/GmsCore.apk': 'com.google.android.gms',
    'system/product/priv-app/Phonesky/Phonesky.apk': 'com.android.vending',
    'system/system_ext/priv-app/GoogleServicesFramework/GoogleServicesFramework.apk':
        'com.google.android.gsf',
}
XML = (
    'system/product/etc/permissions/privapp-permissions-google-product.xml',
    'system/system_ext/etc/permissions/privapp-permissions-google-system-ext.xml',
    'system/product/etc/sysconfig/google-hiddenapi-package-allowlist.xml',
    'system/product/etc/sysconfig/google.xml',
)
LABEL = b'u:object_r:system_file:s0\0'


def filter_config(data):
    root = ET.fromstring(data)
    for item in list(root):
        package = item.get('package') or item.get('service', '').split('/')[0]
        if package not in APK.values() and item.tag != 'allow-implicit-broadcast':
            root.remove(item)
    require(len(root) > 0, 'empty Google configuration')
    ET.indent(root)
    return ET.tostring(root, encoding='utf-8', xml_declaration=True)


def check_apk(path, package):
    jar = os.environ.get('APKSIGNER_JAR')
    signer = ['java', '-jar', jar] if jar else ['apksigner']
    result = subprocess.check_output(
        signer + ['verify', '--min-sdk-version', '34', '--max-sdk-version', '34',
                  '--print-certs', path], text=True)
    cert = re.search(r'Signer #1 certificate SHA-256 digest: ([0-9a-f]{64})', result)
    require(cert, f'{package}: missing signer')
    data = subprocess.check_output(['aapt', 'dump', 'xmltree', path, 'AndroidManifest.xml'],
                                   text=True, errors='replace')
    actual = re.search(r'\bpackage="([^"]+)"', data)
    require(actual and actual[1] == package, f'{package}: wrong APK')
    print(package, cert[1])


def prepare(archive, work):
    require(digest(archive) == ZIP_SHA256, 'wrong MindTheGapps SHA-256')
    files = {}
    with zipfile.ZipFile(archive) as source:
        require(source.read('build.prop').splitlines() ==
                [b'arch=arm64', b'version=34', b'version_nice=14.0.0'], 'wrong GApps target')
        for name in (*APK, *XML):
            dest = work / Path(name).name
            if name in APK:
                with source.open(name) as src, dest.open('xb') as out:
                    shutil.copyfileobj(src, out)
                check_apk(dest, APK[name])
            else:
                dest.write_bytes(filter_config(source.read(name)))
            files['/' + name] = dest
    return files


def debugfs(image, commands, write=False, cwd=None):
    image = image.resolve()
    result = subprocess.run(['debugfs', *(['-w'] if write else []), '-f', '-', image],
                            input=''.join(c + '\n' for c in commands), text=True,
                            capture_output=True, check=True, cwd=cwd or image.parent,
                            env={**os.environ, 'LC_ALL': 'C'})
    # debugfs can return zero after a failed command.
    require(result.stderr.startswith('debugfs ') and len(result.stderr.splitlines()) == 1,
            result.stderr)
    parts = result.stdout.split('debugfs: ')[1:]
    require(len(parts) == len(commands), 'incomplete debugfs results')
    return [p.partition('\n')[2] for p in parts]


def apk_dirs(files):
    return sorted({str(Path(p).parent) for p in files if p.endswith('.apk')})


def add_files(image, work, files):
    label = work / 'label'
    label.write_bytes(LABEL)
    dirs = apk_dirs(files)
    commands = []
    # Only use fixed member names, with host files relative to the private workspace.
    for path in [*dirs, *files]:
        is_dir = path in dirs
        commands.append(f'mkdir {path}' if is_dir else f'write {files[path].name} {path}')
        mode = '040755' if is_dir else '0100644'
        commands.extend([f'set_inode_field {path} mode {mode}',
                         f'set_inode_field {path} uid 0', f'set_inode_field {path} gid 0',
                         f'ea_set -f label {path} security.selinux'])
    debugfs(image, commands, write=True)
    verify_files(image, work, files)


def verify_files(image, work, files):
    dirs = apk_dirs(files)
    for path in [*dirs, *files]:
        stat, = debugfs(image, [f'stat {path}'])
        mode = '0755' if path in dirs else '0644'
        require(re.search(rf'Mode:\s+{mode}\b', stat) and
                re.search(r'User:\s+0\s+Group:\s+0\b', stat) and
                r'security.selinux (26) = "u:object_r:system_file:s0\000"' in stat,
                f'{path}: wrong metadata')
        if path in files:
            dest = work / 'readback'
            debugfs(image, [f'dump {path} readback'], cwd=work)
            require(digest(dest) == digest(files[path]), f'{path}: wrong content')
            dest.unlink()


def check_inputs(*paths):
    for path in paths:
        require(path.is_file() and not path.is_symlink(), 'expected regular input')


def check_reference(image, archive):
    """Recheck the known ext4 and the add-on without modifying either input."""
    check_inputs(image, archive)
    require(image.stat().st_size == TARGET_MIB * 1024**2, 'wrong image size')
    checksum = digest(image)
    require(checksum == PROFILES['MindTheGapps'], 'wrong MindTheGapps image SHA-256')
    subprocess.run(['e2fsck', '-fn', image], check=True, capture_output=True)
    with tempfile.TemporaryDirectory(dir=image.parent) as tmp:
        work = Path(tmp).resolve()
        verify_files(image, work, prepare(archive, work))
    return checksum


def build(source, archive, out):
    require(not out.exists() and not out.is_symlink(), 'output already exists')
    check_inputs(source, archive)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        work = Path(tmp).resolve()
        files = prepare(archive, work)
        image = work / 'system.img'
        shutil.copyfile(source, image)
        image.chmod(0o600)
        require(digest(image) == PROFILES['bvN'], 'wrong Vanilla SHA-256')
        subprocess.run(['e2fsck', '-fn', image], check=True, capture_output=True)
        with image.open('r+b') as stream:
            stream.truncate(EXT4_BYTES)
        subprocess.run(['resize2fs', image, f'{TARGET_MIB}M'], check=True, capture_output=True)
        add_files(image, work, files)
        subprocess.run(['e2fsck', '-fn', image], check=True, capture_output=True)
        require(image.stat().st_size == TARGET_MIB * 1024**2, 'wrong image size')
        checksum = digest(image)
        # Exclusive publication on the same filesystem, even if another build finished first.
        os.link(image, out)
        return checksum


if __name__ == '__main__':
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('vanilla', type=Path, nargs='?', help='original Vanilla image to copy')
    mode.add_argument('--check', action='store_true', help='verify the existing reference image')
    args = parser.parse_args()
    require(not PRIVATE.is_symlink(), 'invalid private directory')
    output = PRIVATE / 'system.img'
    if args.check:
        checksum = check_reference(output, PRIVATE / ZIP)
    else:
        checksum = build(args.vanilla, PRIVATE / ZIP, output)
    print(checksum, output.name)
