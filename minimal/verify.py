from pathlib import Path
import subprocess as sp,mmap
a=next(Path('google').glob('*.img'))
b=Path('minimal/candidate.img')
def batch(img,cmds):
 r=sp.run(['debugfs','-f','-',img],input=''.join(c+'\n' for c in cmds),capture_output=True,text=True,check=True)
 assert len(r.stderr.splitlines())==1,r.stderr[:300]
 parts=r.stdout.split('debugfs: ')[1:]
 assert len(parts)==len(cmds)
 return [p.split('\n',1)[1] for p in parts]
def tree(img):
 result={'':('2','040755','0','0','')}
 todo=['']
 while todo:
  dirs,todo=todo,[]
  for d,l in zip(dirs,batch(img,['ls -p <'+result[p][0]+'>' for p in dirs])):
   for row in l.splitlines():
    if not row:continue
    _,ino,mode,u,g,n,size,_=row.split('/')
    if ino=='0' or n in ('.','..'):continue
    p=d+'/'+n
    result[p]=(ino,mode,u,g,size)
    if mode.startswith('04'):todo.append(p)
 return result
x,y=tree(a),tree(b)
removed=Path('minimal/removed').read_text().splitlines()
assert set(x)-set(y)==set(removed+[d+'/'+d.split('/')[-1]+'.apk' for d in removed])
assert all(x[p]==v for p,v in y.items())
files=[v[0] for v in y.values() if not v[1].startswith('04')]
cmds=['stat <'+i+'>' for i in files]+['ea_list <'+v[0]+'>' for v in y.values()]
assert batch(a,cmds)==batch(b,cmds)
blocks=set(map(int,' '.join(batch(a,['blocks <'+i+'>' for i in files])).split()))
print(len(y),'paths, metadata and xattrs match, checking',len(blocks),'blocks',flush=True)
with a.open('rb') as f,b.open('rb') as g:
 u,v=[mmap.mmap(t.fileno(),0,access=mmap.ACCESS_READ) for t in (f,g)]
 for i in sorted(blocks):
  assert u[i*4096:i*4096+4096]==v[i*4096:i*4096+4096],i
print('All retained file blocks match')
