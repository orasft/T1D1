import os,fcntl,ctypes,struct,pathlib
p=pathlib.Path('/sys/bus/usb/devices/3-4')
def check():
 assert [(p/i).read_text().strip() for i in ('idVendor','idProduct','bcdDevice')]==['1782','4d00','0202']
 return int((p/'devnum').read_text())
n=check()
raise RuntimeError("Template only: use a verified live USB session")  # SESSION_GUARD
fd=os.open('/dev/bus/usb/003/%03d'%n,os.O_RDWR)
assert n==check()
def bulk(ep,data):
 buf=ctypes.create_string_buffer(data) if type(data)==int else ctypes.create_string_buffer(data,len(data))
 arg=bytearray(struct.pack('@IIIP',ep,len(buf),6000,ctypes.addressof(buf)))
 count=fcntl.ioctl(fd,0xc0185502,arg)
 return buf.raw[:count]
fcntl.ioctl(fd,0x8004550f,struct.pack('I',0))
import binascii,hashlib,time,sys
def crc(x):
 assert len(x)%2==0
 v=sum(struct.unpack('>'+str(len(x)//2)+'H',x))
 while v>65535:v=(v&65535)+(v>>16)
 return struct.pack('>H',65535-v)
def cmd(op,data=b'',want=0x80):
 assert op in [0x10,0x11,0x12]
 b=struct.pack('>HH',op,len(data))+data
 fr=b'~'+(b+crc(b)).replace(b'\x7d',b'\x7d\x5d').replace(b'~',b'\x7d\x5e')+b'~'
 assert bulk(6,fr)==fr
 r=bulk(0x85,32768)
 while r and not r.endswith(b'~') and len(r)<131072:r+=bulk(0x85,32768)
 assert r.startswith(b'~') and r.endswith(b'~'),len(r)
 d=r[1:-1].replace(b'\x7d\x5e',b'~').replace(b'\x7d\x5d',b'\x7d')
 assert len(d)>=6 and int.from_bytes(d[2:4],'big')==len(d)-6,(len(d),d[:4].hex())
 assert d[-2:]==crc(d[:-2]),'integrity'
 assert int.from_bytes(d[:2],'big')==want,(hex(op),d[:4].hex())
 return d[4:-2]
def header(name,size):
 return name.encode('utf-16le').ljust(72,b'\0')+struct.pack('<I',size)
def readpart(name,size,offset=0):
 cmd(16,header(name,size+offset))
 try:
  out=bytearray()
  while len(out)<size:
   m=min(8192,size-len(out))
   a=cmd(17,struct.pack('<II',m,offset+len(out)),0x93)
   assert len(a)==m
   out+=a
  return out
 finally:cmd(18)
