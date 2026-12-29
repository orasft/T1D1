import struct
start=1884160*512
end=start+479227904
pos=0
with open('stock/super.img','rb') as f,open('review/factory-vendor.erofs','xb') as o:
 magic,maj,mi,fh,ch,bs,blocks,num,c=struct.unpack('<IHHHHIIII',f.read(28))
 assert magic==0xed26ff3a and fh==28 and ch==12
 for _ in range(num):
  kind,_,nb,size=struct.unpack('<HHII',f.read(ch))
  nxt=pos+nb*bs
  offset=f.tell()
  lo=max(start,pos)
  hi=min(end,nxt)
  if hi>lo:
   assert o.tell()==lo-start
   if kind==0xcac1:
    f.seek(lo-pos,1)
    left=hi-lo
    while left:
     b=f.read(min(4<<20,left));assert b;o.write(b);left-=len(b)
   elif kind==0xcac2:o.write(f.read(4)*((hi-lo)//4))
   else:assert kind==0xcac3;o.seek(hi-lo,1)
  pos=nxt; f.seek(offset+size-ch)
  if pos>=end:break
 o.truncate(end-start)
