"""Детерминированная упаковка APK с выравниванием несжатых элементов."""
import struct
import sys
import zipfile


def normalize(source, target):
    with zipfile.ZipFile(source) as src, zipfile.ZipFile(target, 'x') as out:
        for name in sorted(src.namelist()):
            if name.endswith('/'):
                continue
            entry = zipfile.ZipInfo(name)
            entry.compress_type = src.getinfo(name).compress_type
            if entry.compress_type == zipfile.ZIP_STORED:
                end = out.fp.tell() + 30 + len(name.encode())
                pad = (-end) % 4
                if pad:
                    entry.extra = struct.pack('<HH', 0xFFFF, pad) + bytes(pad)
            out.writestr(entry, src.read(name))


if __name__ == '__main__':
    normalize(*sys.argv[1:])
