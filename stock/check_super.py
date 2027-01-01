"""Verify a local raw T1D1 V1.04 super image, including all gaps."""
import argparse
from contextlib import ExitStack
import hashlib
import os
from pathlib import Path
import stat
import tempfile

ROOT = Path(__file__).resolve().parents[1]
RAW_SIZE = 5872025600
RAW_SHA256 = '0b053a38a5b80150ed663d58d55d7676f1d09843aa7bf778af6eb63fd8e657c6'
# LP name, first 512-byte sector, length in bytes, SHA-256 including the footer.
PARTITIONS = (
    ('system_a', 2048, 607293440,
     '5d4ec28991c4e2b7001ce156912d77dc488c2ef1c11e9bc14adfb0d7bd40e65d'),
    ('system_ext_a', 1189888, 354795520,
     'edff9a9b346013bdccc14d01f7abf0bd44304096a27665a5568dce9f62c8fce0'),
    ('vendor_a', 1884160, 479227904,
     'f3fce103b554acec1c5a7b856b8f1fcbfde265667dacf0d3edfea18a9e7937d4'),
    ('product_a', 2822144, 1776271360,
     'fc0a3c6ce5b29d79d64e9e7207d499456a0043305fd87c8d41892050da055124'),
    ('odm_a', 6291456, 236306432,
     '081d99d0f6b6483648a8c012dc30c38f97aec5ace6808fa67b8d5aa98c68874a'),
    ('vendor_dlkm_a', 6754304, 7348224,
     '87564f471e7b880a75e0fd0a00152ca69ccbbee421f1fa4d8fc63539692aae88'),
)


def consume(src, length, whole, dest=None):
    if length < 0:
        raise ValueError('overlapping extents')
    part = hashlib.sha256()
    while length:
        chunk = src.read(min(length, 1024 * 1024))
        if not chunk:
            raise ValueError('truncated super')
        whole.update(chunk)
        part.update(chunk)
        if dest is not None:
            dest.write(chunk)
        length -= len(chunk)
    return part.hexdigest()


def verify(path, save_system=False):
    """Publish a private copy only after verifying the entire input and copy."""
    whole = hashlib.sha256()
    with ExitStack() as stack:
        if not stat.S_ISREG(path.lstat().st_mode):
            raise ValueError('expected a regular file')
        src = stack.enter_context(path.open('rb'))
        if os.fstat(src.fileno()).st_size != RAW_SIZE:
            raise ValueError('unexpected raw super size')
        for name, sector, size, expected in PARTITIONS:
            consume(src, sector * 512 - src.tell(), whole)
            if save_system and name == 'system_a':
                tmp = stack.enter_context(tempfile.TemporaryDirectory(dir=ROOT / 'stock'))
                copy = Path(tmp) / 'system_a.img'
                with copy.open('xb') as dest:
                    os.fchmod(dest.fileno(), 0o600)
                    actual = consume(src, size, whole, dest)
                with copy.open('rb') as saved:
                    if hashlib.file_digest(saved, 'sha256').hexdigest() != expected:
                        raise ValueError('system_a copy SHA-256 mismatch')
            else:
                actual = consume(src, size, whole)
            if actual != expected:
                raise ValueError(f'{name} SHA-256 mismatch')
        consume(src, RAW_SIZE - src.tell(), whole)
        if src.read(1) or whole.hexdigest() != RAW_SHA256:
            raise ValueError('full super SHA-256 mismatch')
        if save_system:
            os.link(copy, ROOT / 'stock' / copy.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw', type=Path)
    parser.add_argument('--save-system', action='store_true',
                        help='create stock/system_a.img without overwriting')
    args = parser.parse_args()
    try:
        verify(args.raw, args.save_system)
    except (ValueError, OSError) as exc:
        parser.exit(1, f'{exc}\n')
    for name, _, size, checksum in PARTITIONS:
        print(checksum, name, size)
    print(RAW_SHA256, 'super.raw', RAW_SIZE)


if __name__ == '__main__':
    main()
