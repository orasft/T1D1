import pactool as p,hashlib,struct,os
pac='Firmware.pac'
d=p.parse(pac)
print(d['prd'],d['prdver'],d['size'],flush=True)
assert d['size']==os.stat(pac).st_size and p.cmd_crc(pac)
with open(pac,'rb') as f:
 for e in d['ents']:
  name=e['name'].lower()
  if not any(k in name for k in ('boot','super','vbmeta','dtbo')):continue
  print(e['id'],name,e['size'],flush=True)
  if name not in ['boot.img','vendor_boot.img','init_boot.img','super.img','vbmeta.img']:continue
  f.seek(e['off']); left=e['size']; h=hashlib.sha256()
  with open(name,'xb') as o:
   while left:
    b=f.read(min(8388608,left));assert b
    o.write(b);h.update(b);left-=len(b)
  print(h.hexdigest(),name,flush=True)
  b=open(name,'rb').read(64)
  if b.startswith(b'ANDROID!'):print('version',struct.unpack_from('<I',b,40)[0],'kernel/ramdisk',struct.unpack_from('<II',b,8))
