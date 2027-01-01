"""List APK manifests in the known T1D1 ext4 GSIs without mounting them."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile

PROFILES = {
    'MIN-RU': 'bea4b425a5f405d64452f5decaa9b552f846a187abb73b4fd1863bac7126bd92',
    'bvN': '4cdc47efd462950c54c2d61f3466d9722051e80ccef2b7010e5e3a4187611065',
    # Unsigned ext4 from the T1D1 test stand, before the separate AVB signing step.
    'MindTheGapps': '91527eb6d97eebd3968d2072d924ed633a5adde34aa70b724b666d73636f4c23',
    'bgN': '747a2a186bd8fef3c208ca6860a3176a10e6d513779c86c017e09c71bc7c2951',
}


def entries(image, directory):
    result = subprocess.check_output(
        ['debugfs', '-R', 'ls -p ' + directory, image], text=True,
        stderr=subprocess.DEVNULL)
    if not result.startswith('/'):
        raise ValueError(f'Cannot list {directory}')
    for row in result.splitlines():
        if not row:
            continue
        _, inode, mode, _, _, name, *_ = row.split('/')
        if inode == '0' or name in ('.', '..'):
            continue
        path = directory + '/' + name
        if mode.startswith('04'):
            yield from entries(image, path)
        elif name.endswith('.apk'):
            yield path


def inspect(image, path, apk):
    subprocess.run(['debugfs', '-R', f'dump {path} {apk}', image],
                   stderr=subprocess.DEVNULL, check=True)
    data = subprocess.check_output(['aapt', 'dump', 'xmltree', apk, 'AndroidManifest.xml'],
                                   text=True, errors='replace')
    apk.unlink()
    package = re.search(r'\bpackage="([^"]+)"', data)
    if not package:
        raise ValueError(path)
    intents = sorted(set(re.findall(r'"android\.intent\.(?:action|category)\.([A-Z_]+)"', data)))
    return package[1], path, ','.join(intents)


def inventory(image):
    with image.open('rb') as stream:
        digest = hashlib.file_digest(stream, 'sha256').hexdigest()
    if digest not in PROFILES.values():
        raise ValueError('Unknown GSI SHA-256')
    with tempfile.TemporaryDirectory() as tmp:
        apk = Path(tmp) / 'current.apk'
        for root in ['/system', '/system/product', '/system/system_ext']:
            for folder in ['/app', '/priv-app']:
                for path in entries(image, root + folder):
                    yield inspect(image, path, apk)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path)
    rows = sorted(inventory(parser.parse_args().image))
    print('package', 'apk', 'intent_names', sep='\t')
    for row in rows:
        print(*row, sep='\t')
