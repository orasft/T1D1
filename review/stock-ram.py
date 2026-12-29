import os,fcntl,ctypes,struct,pathlib
p=pathlib.Path('/sys/bus/usb/devices/3-4')
def check():
 assert [(p/i).read_text().strip() for i in ('idVendor','idProduct','bcdDevice')]==['1782','4d00','0202']
 return int((p/'devnum').read_text())
n=check()
fd=os.open('/dev/bus/usb/003/%03d'%n,os.O_RDWR)
assert n==check()
def bulk(ep,data):
 buf=ctypes.create_string_buffer(data) if type(data)==int else ctypes.create_string_buffer(data,len(data))
 arg=bytearray(struct.pack('@IIIP',ep,len(buf),1200,ctypes.addressof(buf)))
 count=fcntl.ioctl(fd,0xc0185502,arg)
 return buf.raw[:count]
fcntl.ioctl(fd,0x8004550f,struct.pack('I',0))
import binascii,hashlib,time,sys
def crc(x):return struct.pack('>H',binascii.crc_hqx(x,0))
def recv():
 r=bulk(0x85,4096)
 assert r.startswith(b'~') and r.endswith(b'~'),len(r)
 d=r[1:-1].replace(b'\x7d\x5e',b'~').replace(b'\x7d\x5d',b'\x7d')
 assert len(d)>=6 and int.from_bytes(d[2:4],'big')==len(d)-6
 return d
def send(op,data=b''):
 body=struct.pack('>HH',op,len(data))+data
 frame=b'~'+(body+crc(body)).replace(b'\x7d',b'\x7d\x5d').replace(b'~',b'\x7d\x5e')+b'~'
 assert bulk(6,frame)==frame
 reply=recv()
 assert reply==bytes.fromhex('00800000')+crc(bytes.fromhex('00800000')),(op,reply[:4].hex())
try:
 b=pathlib.Path('review/FDL.stock').read_bytes()
 assert hashlib.sha256(b).hexdigest()=='cdc190e4710a1adb858bc26211f8bf459f101daecb60987f560c8d7612982e1a'
 if len(sys.argv)==2:
  assert n==int(sys.argv[1])
 else:
  bulk(6,b'~')
  assert recv()==bytes.fromhex('00810006535052443300570a')
  send(0)
 print('T1D1 factory FDL1 only, RAM, USB session',n,flush=True)
 send(1,struct.pack('>II',0x65000800,len(b)))
 for i in range(0,len(b),528):send(2,b[i:i+528])
 send(3)
 print('FDL1 received',flush=True)
 send(4)
 print('FDL1 launch acknowledged',flush=True)
 time.sleep(.45)
 bulk(6,b'~')
 r=recv()
 print('FDL1 version',repr(r[:64]),flush=True)
finally:os.close(fd)
