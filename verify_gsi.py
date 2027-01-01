from pathlib import Path
import gzip, hashlib, json, re, sys, struct, os
for arg in sys.argv[1:]:
 p=Path(arg)
 html=next(Path('.').glob(p.name[:10]+'-*.html')).read_text()
 meta=json.loads(re.search(r'\{"name":"'+re.escape(p.name)+'",[^}]*}',html)[0])
 hashes={}
 for alg in ('sha256','sha1','md5'):
  with p.open('rb') as f: hashes[alg]=hashlib.file_digest(f,alg).hexdigest()
  if meta.get(alg) and hashes[alg]!=meta[alg]: raise ValueError(alg)
  print(p,alg,hashes[alg], 'matched' if meta.get(alg) else 'local',flush=True)
 if not (meta.get('sha256') or meta.get('sha1')):raise ValueError('no digest')
 dest=p.with_suffix('')
 save='bgN' in p.name
 tmp=dest.with_suffix('.img.tmp')
 with gzip.open(p) as src, open(tmp if save else os.devnull,'wb') as out:
  n=0
  while data:=src.read(4194304):
   if not n:
    if data[1080:1082]!=b'\x53\xef':raise ValueError('ext4')
    fs=struct.unpack_from('<I',data,1028)[0]*(1024<<struct.unpack_from('<I',data,1048)[0])
   n+=len(data)
   if n>4500000000:raise ValueError(n)
   if save:out.write(data)
 if fs>n or n%4096:raise ValueError((fs,n))
 print(p,'gzip OK, ext4 bytes',fs,'image bytes',n,flush=True)
 if save:tmp.replace(dest)
 Path(str(p)+'.sha256').write_text(hashes['sha256']+'  '+str(p)+'\n')
