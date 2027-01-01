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
 arg=bytearray(struct.pack('@IIIP',ep,len(buf),6000,ctypes.addressof(buf)))
 count=fcntl.ioctl(fd,0xc0185502,arg)
 return buf.raw[:count]
fcntl.ioctl(fd,0x8004550f,struct.pack('I',0))
import binascii,hashlib,time,sys
def crc(x):return struct.pack('>H',binascii.crc_hqx(x,0))
def recv():
 r=bulk(0x85,32768)
 assert r.startswith(b'~') and r.endswith(b'~'),len(r)
 d=r[1:-1].replace(b'\x7d\x5e',b'~').replace(b'\x7d\x5d',b'\x7d')
 assert len(d)>=6 and int.from_bytes(d[2:4],'big')==len(d)-6
 return d
def send(op,data=b''):
 body=struct.pack('>HH',op,len(data))+data
 frame=b'~'+(body+crc(body)).replace(b'\x7d',b'\x7d\x5d').replace(b'~',b'\x7d\x5e')+b'~'
 assert bulk(6,frame)==frame
 reply=recv()
 assert reply[-2:]==crc(reply[:-2]),(op,reply[:4].hex())
 if op==4: print("FDL2 reply",reply[:4].hex(),len(reply),flush=True)
 else: assert reply[:4]==bytes.fromhex("00800000"),(op,reply[:4].hex())
def crc(x):
 assert len(x)%2==0
 v=sum(struct.unpack('>'+str(len(x)//2)+'H',x))
 while v>65535:v=(v&65535)+(v>>16)
 return struct.pack('>H',65535-v)
try:
 assert n==int(sys.argv[1])
 b=pathlib.Path('review/FDL2.stock').read_bytes()
 assert hashlib.sha256(b).hexdigest()=='49e2fbdc92ffd66b6494e2cac0f36c52fbabe1cd54c437779e037d9dd391e918'
 send(0)
 print('FDL1 connected',flush=True)
 send(1,struct.pack('>II',0x9EFFFE00,len(b)))
 for i in range(0,len(b),1024):send(2,b[i:i+1024])
 send(3)
 print('stock FDL2 received in RAM',flush=True)
 send(4)
finally:os.close(fd)
