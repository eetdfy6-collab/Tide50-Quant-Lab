from common import *
import subprocess,tempfile
dest=Path(sys.argv[1]);dest.mkdir(parents=True,exist_ok=True)
def ok(f):
 if not f.is_file() or f.is_symlink() or any(i.startswith('.') or i in ('__pycache__','raw','node_modules') for i in f.parts):return False
 if f.parts[0]=='jan':return len(f.parts)==2 and f.name in ('BTC.json','ETH.json','pull.py','archives.py','pull.py.diff','archives.py.diff')
 if len(f.parts)==1:return f.name in ('冻结计划.md','复算说明.md','common.py','build.py','check.py','events.mjs','events.mjs.diff','run.mjs','regime.mjs','regime.mjs.diff','windows.py','verify.py','pack.py','template.html','report.py','testpage.py','extra.mjs')
 return f.parts[0] in ('archive','src','out','reports','checkS') and (f.suffix in ('.py','.csv','.mjs','.json','.html','.md','.diff') or f.name in ('SOURCE','layout.txt'))
hashes={}
for f in sorted(Path('.').rglob('*')):
 if ok(f):
  b=f.read_bytes()
  if f.name!='pack.py':assert all(t not in b for t in (b'workers.dev',b'.dpapi',b'github_pat_',b'ghp_',b'apiToken',b'PRIVATE KEY',b'Authorization: Bearer')),f
  hashes[f.as_posix()]=sha(b)
manifest=''.join(v+'  '+k+'\n' for k,v in hashes.items()).encode()
zpath=dest/'四项P0研究与复算.zip'
if not zpath.exists():
 with zipfile.ZipFile(zpath,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
  for n in hashes:z.write(n,n)
  z.writestr('SHA256SUMS',manifest)
with zipfile.ZipFile(zpath) as z,tempfile.TemporaryDirectory(prefix='Tide-P0-') as temp:
 assert z.testzip() is None and set(z.namelist())==set(hashes)|{'SHA256SUMS'} and z.read('SHA256SUMS')==manifest
 z.extractall(temp)
 print('PASS ZIP CRC',len(hashes),'files',flush=True)
 subprocess.run([sys.executable,'-B','-X','utf8','verify.py'],cwd=temp,check=True)
 for n in ('四项P0研究.html','顺序自查.csv','策略对照.csv','逐笔交易.csv','提前止损对照.csv','移动止盈核对.csv','首月风险.csv','90天独立复算.csv','月度门槛.csv','低于本金和利润集中.csv','同向重叠.csv','连续账户风险.csv','连续开仓月份.csv'):
  b=(Path(temp)/'reports'/n).read_bytes();f=dest/n
  if not f.exists():
   with f.open('xb') as fp:fp.write(b)
  assert f.read_bytes()==b and sha(b)==hashes['reports/'+n]
  print(n,len(b),sha(b)[:16],flush=True)
print('PASS delivery',zpath.stat().st_size,sha(zpath.read_bytes()))
