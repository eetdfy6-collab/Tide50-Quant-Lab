from prepare import *
import subprocess,tempfile
dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
def ok(f):
 if f.is_symlink() or not f.is_file() or any(a.startswith('.') or a=='__pycache__' for a in f.parts):return False
 if f.name in ('SHA256SUMS','orders.preflight'):return False
 if len(f.parts)==1:return f.suffix in ('.mjs','.py','.md','.html')
 return f.parts[0] in ('archive','audit','base','fresh','jan','out','reports','src') and (f.suffix in ('.py','.csv','.mjs','.md','.json','.diff','.html') or f.name in ('SOURCE','layout.txt'))
files={}
for p in sorted(Path('.').rglob('*')):
 if ok(p):
  b=p.read_bytes()
  if p.name!='pack.py':assert all(t not in b for t in (b'workers.dev',b'.dpapi',b'github_pat_',b'ghp_',b'apiToken',b'PRIVATE KEY',b'Authorization: Bearer')),p
  files[p.as_posix()]=sha(b)
manifest=''.join(h+'  '+p+'\n' for p,h in files.items()).encode()
destfile=dest/'震荡与双币复算.zip'
if not destfile.exists():
 with zipfile.ZipFile(destfile,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
  for p in files:z.write(p,p)
  z.writestr('SHA256SUMS',manifest)
with zipfile.ZipFile(destfile) as z,tempfile.TemporaryDirectory(prefix='Wave-') as temp:
 assert z.testzip() is None and set(z.namelist())==set(files)|{'SHA256SUMS'} and z.read('SHA256SUMS')==manifest
 z.extractall(temp)
 print('PASS ZIP CRC',len(files),'files',flush=True)
 subprocess.run([sys.executable,'-B','-X','utf8','verify.py'],cwd=temp,check=True)
 for n,h in files.items():
  if not n.startswith('reports/') and n not in ['复算说明.md','研究约定.md']:continue
  f=dest/Path(n).name;b=(Path(temp)/n).read_bytes()
  if not f.exists():
   with f.open('xb') as fp:fp.write(b)
  assert f.read_bytes()==b and sha(b)==h
  print(f.name,len(b),h[:12])
print('PASS delivery',destfile.stat().st_size,sha(destfile.read_bytes()))
