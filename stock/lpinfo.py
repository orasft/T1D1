import struct, sys, json
f = open(sys.argv[1], 'rb')
f.seek(4096); g = f.read(4096)
magic, ssize = struct.unpack_from('<II', g, 0)
mmax, slots, lbs = struct.unpack_from('<III', g, 40)
print('geometry magic %x metadata_max %d slots %d lbs %d' % (magic, mmax, slots, lbs))
f.seek(4096 + 4096*2); h = f.read(mmax)
m, maj, mnr, hsz = struct.unpack_from('<IHHI', h, 0)
tsz = struct.unpack_from('<I', h, 44)[0]
descs = [struct.unpack_from('<III', h, 80 + 12*i) for i in range(4)]
flags = struct.unpack_from('<I', h, 128)[0] if hsz >= 132 else None
print('header v%d.%d hsz %d tables %d flags %s' % (maj, mnr, hsz, tsz, flags))
t = h[hsz:hsz+tsz]
def ent(i): return descs[i]
po, pn, ps = ent(0); eo, en, es = ent(1); go, gn, gs = ent(2); bo, bn, bs = ent(3)
groups = []
for i in range(gn):
    name, fl, mx = struct.unpack_from('<36sIQ', t, go + i*gs); groups.append(name.rstrip(b'\0').decode()); print('group', groups[-1], fl, mx)
for i in range(bn):
    fls, al, alo, size, name, fl = struct.unpack_from('<QIIQ36sI', t, bo + i*bs); print('blockdev', name.rstrip(b'\0').decode(), 'first_sector', fls, 'align', al, alo, 'size', size, 'flags', fl)
exts = [struct.unpack_from('<QIQI', t, eo + i*es) for i in range(en)]
for i in range(pn):
    name, attr, fe, ne, gi = struct.unpack_from('<36sIIII', t, po + i*ps)
    sz = sum(exts[fe+k][0] for k in range(ne)) * 512
    print('part', name.rstrip(b'\0').decode(), 'attr', attr, 'group', groups[gi], 'size', sz, [exts[fe+k] for k in range(ne)])