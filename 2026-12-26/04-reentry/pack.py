from prep import *
import tempfile,subprocess
dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
def keep(f):
 if not f.is_file() or f.is_symlink() or any(a.startswith('.') or a in ('__pycache__','node_modules','raw') for a in f.parts):return False
 if len(f.parts)==1:return f.name in ('prep.py','build.py','events.mjs','study.mjs','after.mjs','audit.py','report.py','verify.py','testpage.py','冻结方案.md','补充说明.md','template.html','pack.py')
 if f.parts[0]=='fresh':return len(f.parts)==2 and f.name in ('BTC.json','ETH.json','pull.py','archives.py','pull.py.diff','archives.py.diff')
 return f.parts[0] in ('prior','src','out','reports') and f.suffix in ('.csv','.json','.mjs','.py','.html','.md','.diff')
hashes={}
for f in sorted(Path('.').rglob('*')):
 if keep(f):
  b=f.read_bytes()
  if f.name!='pack.py':
   assert all(needle not in b for needle in (b'workers.dev',b'.dpapi',b'github_pat_',b'ghp_',b'apiToken',b'PRIVATE KEY',b'Authorization: Bearer')),f
  hashes[f.as_posix()]=sha(b)
manifest=''.join(v+'  '+k+'\n' for k,v in hashes.items()).encode()
zpath=dest/'100倍波段-二次试探-离线复算包.zip'
if not zpath.exists():
 with zipfile.ZipFile(zpath,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
  for n in hashes:z.write(n,n)
  z.writestr('SHA256SUMS',manifest)
with zipfile.ZipFile(zpath) as z,tempfile.TemporaryDirectory(prefix='Tide-retest100-') as t:
 assert z.testzip() is None and set(z.namelist())==set(hashes)|{'SHA256SUMS'} and z.read('SHA256SUMS')==manifest
 z.extractall(t)
 print('PASS ZIP CRC',len(hashes),'files',flush=True)
 subprocess.run([sys.executable,'-B','-X','utf8','verify.py','--all'],cwd=t,check=True)
 for n in ('二次试探研究.html','策略对照.csv','月度达标.csv','15天独立启动.csv','交易成本拆解.csv','止损后跟踪.csv','逐笔差异.csv','二试逐笔.csv'):
  b=(Path(t)/'reports'/n).read_bytes();p=dest/n
  if not p.exists():
   with p.open('xb') as out:out.write(b)
  assert p.read_bytes()==b and sha(b)==hashes['reports/'+n]
  print(n,len(b),sha(b)[:16],flush=True)
print('PASS delivery',zpath.stat().st_size,sha(zpath.read_bytes()))
