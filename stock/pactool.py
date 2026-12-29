#!/usr/bin/env python3
"""Чтение и сборка Spreadtrum/Unisoc PAC (формат BP_R1.0.0, как у заводского Firmware.pac T40 Air).

  pactool.py list  ORIG.pac
  pactool.py crc   ORIG.pac                 проверить CRC заголовка и данных
  pactool.py build ORIG.pac OUT.pac DIR [ID=путь ...]
        Берёт заголовок и таблицу файлов из ORIG.pac, данные каждого файла - из DIR/<имя файла>
        (распакованная заводская прошивка), а для перечисленных ID - из указанного файла.
        Пересчитывает размеры, смещения и обе CRC16.
  pactool.py repack ORIG.pac OUT.pac [ID=путь ...]
        Копирует остальные записи по смещениям из ORIG.pac, без распаковки.
"""
import os, struct, sys
import tempfile

HDR = 2124      # sizeof(PAC header)
ENT = 2580      # sizeof(file entry)

def crc16_table():
    t = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (c >> 1) ^ 0xA001 if c & 1 else c >> 1
        t.append(c)
    return t
_T = crc16_table()

def crc16_arc(data, crc=0):
    t = _T
    for b in data:
        crc = (crc >> 8) ^ t[(crc ^ b) & 0xFF]
    return crc

try:                                  # быстрый вариант на C в WSL, если собран
    import ctypes
    _lib = ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'crc16.so'))
    _lib.crc16.restype = ctypes.c_uint16
    _lib.crc16.argtypes = [ctypes.c_uint16, ctypes.c_char_p, ctypes.c_size_t]
    def crc16_fast(data, crc=0):
        return _lib.crc16(crc, data, len(data))
except OSError:
    crc16_fast = crc16_arc

def wstr(b):
    return b.decode('utf-16le').split('\0')[0]

def parse(path):
    with open(path, 'rb') as f:
        h = f.read(HDR)
        ver = wstr(h[0:48])
        size = struct.unpack_from('<I', h, 48)[0]
        prd = wstr(h[52:564]); prdver = wstr(h[564:1076])
        count, listoff = struct.unpack_from('<II', h, 1076)
        magic, crc1, crc2 = struct.unpack_from('<IHH', h, HDR - 8)
        f.seek(listoff)
        ents = []
        for i in range(count):
            e = f.read(ENT)
            ln = struct.unpack_from('<I', e, 0)[0]
            fid = wstr(e[4:516]); fname = wstr(e[516:1028]); fver = wstr(e[1028:1540])
            fsize, fflag, cflag, off, omit = struct.unpack_from('<IIIII', e, 1540)
            ents.append(dict(raw=bytearray(e), id=fid, name=fname, ver=fver, size=fsize, flag=fflag,
                             check=cflag, off=off, omit=omit))
    return dict(raw=bytearray(h), ver=ver, size=size, prd=prd, prdver=prdver, count=count,
                listoff=listoff, magic=magic, crc1=crc1, crc2=crc2, ents=ents)

def crc_stream(path, start, crc=0, chunk=64 << 20):
    with open(path, 'rb') as f:
        f.seek(start)
        while True:
            b = f.read(chunk)
            if not b:
                return crc
            crc = crc16_fast(b, crc)

def cmd_list(p):
    P = parse(p)
    print('%s  %s  %s  size=%d files=%d list@%d magic=%08x crc1=%04x crc2=%04x' % (
        P['ver'], P['prd'], P['prdver'], P['size'], P['count'], P['listoff'], P['magic'], P['crc1'], P['crc2']))
    for e in P['ents']:
        print('  %-24s %-44s size=%-11d off=%-11d flag=%d check=%d omit=%d' % (
            e['id'], e['name'], e['size'], e['off'], e['flag'], e['check'], e['omit']))
    return P

def cmd_crc(p):
    P = parse(p)
    c1 = crc16_arc(bytes(P['raw'][:HDR - 4]))
    print('crc1 stored %04x computed %04x' % (P['crc1'], c1))
    c2 = crc_stream(p, HDR)
    print('crc2 stored %04x computed %04x' % (P['crc2'], c2))
    return c1 == P['crc1'] and c2 == P['crc2']

def cmd_build(orig, out, srcdir, overrides):
    P = parse(orig)
    off = P['listoff'] + ENT * P['count']
    if P['listoff'] != HDR:
        raise SystemExit('Неподдерживаемое смещение таблицы PAC')
    if srcdir is None:
        if P['ver'] != 'BP_R1.0.0' or P['size'] != os.path.getsize(orig) or off > P['size']:
            raise SystemExit('Некорректный заголовок BP_R1.0.0')
        for key in overrides:
            if not key or sum(e['id'] == key for e in P['ents']) != 1:
                raise SystemExit(f'ID должен однозначно определять запись PAC: {key!r}')
        for e in P['ents']:
            if e['size'] and not (off <= e['off'] <= P['size'] - e['size']):
                raise SystemExit(f'Запись выходит за пределы данных PAC: {e["id"]!r}')
    plan = []
    for e in P['ents']:
        src = None
        src_offset = 0
        if e['id'] in overrides:
            src = overrides[e['id']]
            size = os.path.getsize(src)
        elif srcdir is None:
            src, src_offset, size = orig, e['off'], e['size']
        elif e['name'] and e['size']:
            src = os.path.join(srcdir, e['name'])
            size = os.path.getsize(src)
        else:
            size = 0
        if size >= 1 << 32:
            raise SystemExit('%s: %d байт не помещается в BP_R1.0.0' % (e['id'], size))
        struct.pack_into('<I', e['raw'], 1540, size)
        struct.pack_into('<I', e['raw'], 1552, off if size else 0)
        plan.append((e, src, src_offset, size, off if size else 0))
        off += size
    if off >= 1 << 32:
        raise SystemExit('итоговый PAC %d байт больше 4 ГиБ' % off)
    h = P['raw']
    struct.pack_into('<I', h, 48, off)
    crc = 0
    with open(out, 'wb') as f:
        f.write(b'\0' * HDR)
        f.seek(P['listoff'])
        for e, *_ in plan:
            f.write(e['raw']); crc = crc16_fast(bytes(e['raw']), crc)
        for e, src, src_offset, size, o in plan:
            if not size:
                continue
            assert f.tell() == o
            with open(src, 'rb') as s:
                s.seek(src_offset)
                remaining = size
                while remaining:
                    b = s.read(min(remaining, 64 << 20))
                    if not b:
                        raise SystemExit(f'Неожиданный конец данных для {e["id"]!r}: {src}')
                    f.write(b); crc = crc16_fast(b, crc)
                    remaining -= len(b)
            print('  %-24s %-44s %12d  %s' % (e['id'], e['name'], size, src))
        struct.pack_into('<H', h, HDR - 2, crc)
        struct.pack_into('<H', h, HDR - 4, crc16_arc(bytes(h[:HDR - 4])))
        f.seek(0); f.write(h)
    print('готово: %s, %d байт' % (out, off))


def cmd_repack(orig, out, replacements):
    if os.path.lexists(out):
        raise SystemExit(f'Выходной PAC уже существует: {out}')
    overrides = {}
    for replacement in replacements:
        key, sep, path = replacement.partition('=')
        if not sep or not key or not path or key in overrides:
            raise SystemExit(f'Ожидается неповторяющаяся пара ID=путь: {replacement!r}')
        overrides[key] = path
    with tempfile.TemporaryDirectory(prefix='.pactool-', dir=os.path.dirname(out) or '.') as tmp:
        image = os.path.join(tmp, 'repacked.pac')
        cmd_build(orig, image, None, overrides)
        try:
            os.link(image, out)
        except FileExistsError:
            raise SystemExit(f'Выходной PAC уже существует: {out}') from None

if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'list':
        cmd_list(a[1])
    elif a[0] == 'crc':
        sys.exit(0 if cmd_crc(a[1]) else 1)
    elif a[0] == 'build':
        ov = dict(x.split('=', 1) for x in a[4:])
        cmd_build(a[1], a[2], a[3], ov)
    elif a[0] == 'repack':
        cmd_repack(a[1], a[2], a[3:])
