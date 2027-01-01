import re,struct,zlib
b=open('sysdumpdb.bin','rb').read()
for i in [19,21,31]:
 pos=4780+i*64
 name=b[pos:pos+40].split(b'\0')[0].decode()
 size,off=struct.unpack_from('<II',b,pos+56)
 print(name,off,size)
 d=zlib.decompress(b[off:off+size])
 open(name+'.private','wb').write(d)
 for line in [l for l in re.findall(rb'[ -~]{10,}',d) if re.search(rb'(init:|init |fstab|Failed to mount|panic|fs_mgr|FATAL|First stage|avb_handle|libfs_avb|selinux:)',l,re.I) and not re.search(rb'serial|imei|bootargs|cmdline|address|MAC=|command line',l,re.I)][-28:]:print(line[:190].decode())
