from common import *
import tempfile,subprocess
dest=Path(sys.argv[1]);dest.mkdir(exist_ok=True,parents=True)
files={}
for p in sorted(Path('.').rglob('*')):
 if not p.is_file() or p.is_symlink() or any(x.startswith('.') or x=='__pycache__' for x in p.parts):continue
 if len(p.parts)>1 and p.parts[0] not in ('prior','reserve','audit','results','out','lab'):continue
 if not (p.suffix in ('.py','.md','.mjs','.csv','.diff','.json','.html') or p.name in ('SOURCE','layout.txt') or p.suffix=='.zip' and p.parts[:2]==('reserve','raw')):continue
 b=p.read_bytes()
 if p.name!='pack.py':assert all(s not in b for s in (b'workers.dev',b'github_pat_',b'ghp_',b'apiToken',b'PRIVATE KEY',b'Authorization: Bearer')),p
 files[p.as_posix()]=sha(b)
manifest=''.join(h+'  '+n+'\n' for n,h in files.items()).encode()
path=dest/'行情识别复算.zip'
if not path.exists():
 with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
  for n in files:z.write(n,n)
  z.writestr('SHA256SUMS',manifest)
with tempfile.TemporaryDirectory(prefix='State-') as tmp,zipfile.ZipFile(path) as z:
 assert z.testzip() is None and set(z.namelist())==set(files)|{'SHA256SUMS'} and z.read('SHA256SUMS')==manifest
 z.extractall(tmp)
 print('PASS CRC',len(files),flush=True)
 subprocess.run([sys.executable,'-B','-X','utf8','verify.py','--ui'],cwd=tmp,check=True)
 for n,h in files.items():
  if not n.startswith('results/') and n not in ['复算说明.md','冻结方案.md']:continue
  b=(Path(tmp)/n).read_bytes();dst=dest/Path(n).name
  if not dst.exists():
   with dst.open('xb') as fp:fp.write(b)
  assert dst.read_bytes()==b and sha(b)==h
  print(dst.name,len(b),h[:12])
print('PASS package',path.stat().st_size,sha(path.read_bytes()))
