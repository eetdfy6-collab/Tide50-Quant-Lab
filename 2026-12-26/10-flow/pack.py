from common import *
import subprocess,tempfile
dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
files={}
for p in sorted(Path('.').rglob('*')):
 if not p.is_file() or p.is_symlink() or any(x.startswith('.') or x=='__pycache__' for x in p.parts):continue
 if len(p.parts)>1 and p.parts[0] not in ('prior','baseline','public','reserve','books','lab','out','results'):continue
 if not (p.suffix in ('.py','.mjs','.csv','.json','.jsonl','.diff','.series','.html','.md') or p.name in ('layout.txt','SOURCE')):continue
 b=p.read_bytes()
 if p.name!='pack.py':assert all(k not in b for k in (b'workers.dev',b'.dpapi',b'github_pat_',b'ghp_',b'apiToken',b'PRIVATE KEY',b'Authorization: Bearer')),p
 files[p.as_posix()]=sha(b)
manifest=''.join(h+'  '+p+'\n' for p,h in files.items()).encode()
path=dest/'订单流与持仓量复算.zip'
if not path.exists():
 with zipfile.ZipFile(path,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
  for n in files:z.write(n,n)
  z.writestr('SHA256SUMS',manifest)
with zipfile.ZipFile(path) as z,tempfile.TemporaryDirectory(prefix='Flow-') as tmp:
 assert z.testzip() is None and set(z.namelist())==set(files)|{'SHA256SUMS'} and z.read('SHA256SUMS')==manifest
 print('PASS ZIP CRC',len(files),flush=True)
 z.extractall(tmp)
 subprocess.run([sys.executable,'-B','-X','utf8','verify.py','--ui'],cwd=tmp,check=True)
 for n,h in files.items():
  if not n.startswith('results/') and n not in ['复算说明.md','冻结规则.md']:continue
  b=(Path(tmp)/n).read_bytes();dst=dest/Path(n).name
  if not dst.exists():
   with dst.open('xb') as fp:fp.write(b)
  assert dst.read_bytes()==b and sha(b)==h,n
  print(dst.name,len(b),h[:12])
print('PASS package',path.stat().st_size,sha(path.read_bytes()))
