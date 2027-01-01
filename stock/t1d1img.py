#!/usr/bin/env python3
"""Вспомогательные операции сборки прошивки T1D1 (запуск в WSL от root).

  tree-copyattrs SRC DST     владелец, права и xattr (security.selinux, security.capability)
                             для каждого пути DST берутся из того же пути в SRC
  tree-compare A B           сравнить два дерева: состав, тип, права, владелец, xattr, размер, цель ссылки
  cpio-patch IN OUT [name=file ...] [+name:mode:file ...] [+name/:mode]
                             заменить содержимое записей newc-cpio (метаданные сохраняются)
                             или добавить новые записи (+), конец архива пишется заново
  refooter ORIG BODY OUT     перенести AVB-футер и vbmeta из ORIG на новое тело образа
                             (так же делает Magisk: дескриптор не совпадёт, на разблокированном
                             загрузчике это допустимо, а структура футера остаётся корректной)
"""
import os, stat, struct, sys

def walk(root):
    yield ''
    for d, dirs, files in os.walk(root):
        dirs.sort()
        for n in sorted(dirs + files):
            yield os.path.relpath(os.path.join(d, n), root)

def meta(p):
    st = os.lstat(p)
    xa = {a: os.getxattr(p, a, follow_symlinks=False) for a in sorted(os.listxattr(p, follow_symlinks=False))}
    link = os.readlink(p) if stat.S_ISLNK(st.st_mode) else None
    size = st.st_size if stat.S_ISREG(st.st_mode) else None
    return (stat.S_IFMT(st.st_mode), stat.S_IMODE(st.st_mode), st.st_uid, st.st_gid, xa, size, link)

def tree_copyattrs(src, dst):
    new = []
    for rel in walk(dst):
        s = os.path.join(src, rel); d = os.path.join(dst, rel)
        if not os.path.lexists(s):
            new.append(rel); continue
        st = os.lstat(s)
        os.lchown(d, st.st_uid, st.st_gid)
        if not stat.S_ISLNK(st.st_mode):
            os.chmod(d, stat.S_IMODE(st.st_mode))
        for a in os.listxattr(d, follow_symlinks=False):
            os.removexattr(d, a, follow_symlinks=False)
        for a in os.listxattr(s, follow_symlinks=False):
            os.setxattr(d, a, os.getxattr(s, a, follow_symlinks=False), follow_symlinks=False)
    for rel in new:
        print('НОВЫЙ (без исходных атрибутов):', rel)
    return new

def tree_compare(a, b, quiet=False):
    A = set(walk(a)); B = set(walk(b))
    only_a = sorted(A - B); only_b = sorted(B - A); diff = []
    for rel in sorted(A & B):
        ma = meta(os.path.join(a, rel)); mb = meta(os.path.join(b, rel))
        if ma != mb:
            diff.append((rel, ma, mb))
    print('только в %s: %d, только в %s: %d, различаются: %d, общих: %d' % (a, len(only_a), b, len(only_b), len(diff), len(A & B)))
    if not quiet:
        for r in only_a: print('  -', r)
        for r in only_b: print('  +', r)
        for r, ma, mb in diff: print('  ~', r, ma, '=>', mb)
    return only_a, only_b, diff

# ---------- newc cpio ----------
def cpio_read(data):
    ents = []; off = 0
    while True:
        assert data[off:off + 6] in (b'070701', b'070702'), off
        h = data[off:off + 110]
        f = [int(h[6 + 8 * i: 14 + 8 * i], 16) for i in range(13)]
        namesize, filesize = f[11], f[6]
        name = data[off + 110: off + 110 + namesize - 1].decode()
        p = off + 110 + namesize; p = (p + 3) & ~3
        body = data[p: p + filesize]
        ents.append([h[:6], f, name, body])
        off = (p + filesize + 3) & ~3
        if name == 'TRAILER!!!':
            return ents

def cpio_write(ents):
    out = bytearray()
    for magic, f, name, body in ents:
        f = list(f); f[6] = len(body); f[11] = len(name.encode()) + 1
        out += magic + b''.join(b'%08X' % v for v in f) + name.encode() + b'\0'
        while len(out) % 4: out += b'\0'
        out += body
        while len(out) % 4: out += b'\0'
    return bytes(out)

def cpio_patch(inp, outp, specs):
    ents = cpio_read(open(inp, 'rb').read())
    trailer = ents.pop()
    names = {e[2]: e for e in ents}
    ino = max(e[1][0] for e in ents) + 1
    for s in specs:
        if s.startswith('+'):
            parts = s[1:].split(':')
            name, mode = parts[0], int(parts[1], 8)
            if name.endswith('/'):
                name = name.rstrip('/'); body = b''; mode |= stat.S_IFDIR
            else:
                body = open(parts[2], 'rb').read(); mode |= stat.S_IFREG
            if name in names:
                raise SystemExit('уже есть в cpio: ' + name)
            f = [ino, mode, 0, 0, 2 if stat.S_ISDIR(mode) else 1, 0, len(body), 0, 0, 0, 0, 0, 0]
            ino += 1
            e = [b'070701', f, name, body]; ents.append(e); names[name] = e
            print('добавлено', name, oct(mode), len(body))
        else:
            name, fn = s.split('=', 1)
            e = names[name]; body = open(fn, 'rb').read()
            print('заменено', name, len(e[3]), '->', len(body)); e[3] = body
    ents.append(trailer)
    open(outp, 'wb').write(cpio_write(ents))

# ---------- AVB footer ----------
FOOTER = struct.Struct('>4sLL QQQ 28x')   # AVBf, ver major/minor, original size, vbmeta offset, vbmeta size

def refooter(orig, body, out):
    o = open(orig, 'rb').read()
    magic, vmaj, vmin, osz, voff, vsz = FOOTER.unpack(o[-64:])
    assert magic == b'AVBf'
    vb = o[voff: voff + vsz]
    b = open(body, 'rb').read()
    n = (len(b) + 4095) & ~4095
    if n + vsz + 64 > len(o):
        raise SystemExit('тело %d байт не помещается в раздел %d' % (len(b), len(o)))
    img = bytearray(len(o))
    img[:len(b)] = b
    img[n: n + vsz] = vb
    img[-64:] = FOOTER.pack(magic, vmaj, vmin, n, n, vsz)
    open(out, 'wb').write(img)
    print('%s: тело %d, vbmeta @%d (%d), раздел %d' % (out, len(b), n, vsz, len(o)))

if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'tree-copyattrs':
        tree_copyattrs(a[1], a[2])
    elif a[0] == 'tree-compare':
        tree_compare(a[1], a[2])
    elif a[0] == 'cpio-patch':
        cpio_patch(a[1], a[2], a[3:])
    elif a[0] == 'refooter':
        refooter(a[1], a[2], a[3])
    else:
        raise SystemExit(__doc__)
