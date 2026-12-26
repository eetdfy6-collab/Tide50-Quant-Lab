from common import *
import subprocess,tempfile
dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
def ok(f):
 if not f.is_file() or f.is_symlink() or any(i.startswith('.') or i in ('__pycache__','node_modules','raw') for i in f.parts):return False
 if f.parts[0]=='march':return len(f.parts)==2 and f.name in ('BTC.json','ETH.json','pull.py','archives.py','pull.py.diff','archives.py.diff')
 if len(f.parts)==1:return f.name in ('预先固定的规则.md','研究说明.md','layout.txt','common.py','build.py','analyse.py','events.mjs','events.mjs.diff','run.mjs','regime.mjs','window.py','verify.py','pack.py','template.html','report.py','testpage.py','cut.mjs')
 return f.parts[0] in ('prior','src','auditold','out','reports') and (f.suffix in ('.py','.csv','.mjs','.json','.html','.md','.diff') or f.name=='SOURCE')
hashes={}
for f in sorted(Path('.').rglob('*')):
 if ok(f):
  b=f.read_bytes()
  if f.name!='pack.py':
   assert all(t not in b for t in (b'workers.dev',b'.dpapi',b'github_pat_',b'ghp_',b'apiToken',b'PRIVATE KEY',b'Authorization: Bearer')),f
  hashes[f.as_posix()]=sha(b)
manifest=''.join(v+'  '+k+'\n' for k,v in hashes.items()).encode()
zpath=dest/'100倍行情切换-完整离线复算.zip'
if not zpath.exists():
 with zipfile.ZipFile(zpath,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
  for n in hashes:z.write(n,n)
  z.writestr('SHA256SUMS',manifest)
with zipfile.ZipFile(zpath) as z,tempfile.TemporaryDirectory(prefix='Tide-regime-') as temp:
 assert z.testzip() is None and set(z.namelist())==set(hashes)|{'SHA256SUMS'} and z.read('SHA256SUMS')==manifest
 z.extractall(temp)
 print('PASS ZIP CRC',len(hashes),'files',flush=True)
 subprocess.run([sys.executable,'-B','-X','utf8','verify.py'],cwd=temp,check=True)
 for n in ('行情切换研究.html','方案总览.csv','30天风险.csv','30天无重叠复核.csv','完整月达标.csv','逐笔复盘.csv','回本与利润集中.csv','账户逐月.csv','变化拆解.csv','开仓分解.csv'):
  b=(Path(temp)/'reports'/n).read_bytes();p=dest/n
  if not p.exists():
   with p.open('xb') as out:out.write(b)
  assert p.read_bytes()==b and sha(b)==hashes['reports/'+n]
  print(n,len(b),sha(b)[:16],flush=True)
print('PASS delivery',zpath.stat().st_size,sha(zpath.read_bytes()))
