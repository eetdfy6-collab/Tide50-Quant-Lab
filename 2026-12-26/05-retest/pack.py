from common import *
import subprocess,tempfile
dest=Path(sys.argv[1])
dest.mkdir(parents=True,exist_ok=True)
def ok(f):
 if not f.is_file() or f.is_symlink() or any(a.startswith('.') or a in ('__pycache__','raw','node_modules') for a in f.parts):return False
 if f.parts[0]=='hold':return len(f.parts)==2 and f.name in ('BTC.json','ETH.json','pull.py','archives.py','pull.py.diff','archives.py.diff')
 if len(f.parts)==1:return f.name in ('冻结方案.md','附加实验.md','成交不确定性.md','阅读与复算.md','common.py','build.py','extras.py','audit.py','events.mjs','events.mjs.diff','thin.mjs','run.mjs','bound.mjs','bound.py','month.mjs','month.py','report.py','template.html','verify.py','pack.py','testpage.py')
 return f.parts[0] in ('base','src','out','diagnostic','reports') and (f.suffix in ('.py','.json','.csv','.html','.mjs','.diff','.md') or f.name=='SOURCE')
hashes={}
for f in sorted(Path('.').rglob('*')):
 if ok(f):
  b=f.read_bytes()
  if f.name!='pack.py':
   assert all(t not in b for t in (b'workers.dev',b'.dpapi',b'github_pat_',b'ghp_',b'apiToken',b'PRIVATE KEY',b'Authorization: Bearer')),f
  hashes[f.as_posix()]=sha(b)
manifest=''.join(v+'  '+k+'\n' for k,v in hashes.items()).encode()
zpath=dest/'100倍成交与回踩-完整离线复算.zip'
if not zpath.exists():
 with zipfile.ZipFile(zpath,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=2) as z:
  for n in hashes:z.write(n,n)
  z.writestr('SHA256SUMS',manifest)
with zipfile.ZipFile(zpath) as z,tempfile.TemporaryDirectory(prefix='Tide-price-') as temp:
 assert z.testzip() is None and set(z.namelist())==set(hashes)|{'SHA256SUMS'} and z.read('SHA256SUMS')==manifest
 z.extractall(temp)
 print('PASS ZIP CRC',len(hashes),'files',flush=True)
 subprocess.run([sys.executable,'-B','-X','utf8','verify.py'],cwd=temp,check=True)
 for n in ('100倍成交与回踩研究.html','30天启动风险.csv','30天逐次启动.csv','方案对照.csv','整月达标.csv','15日启动.csv','PW漏单压力.csv','PW逐笔.csv','止损及重仓敏感性.csv','连续账户.csv','变化拆解.csv'):
  b=(Path(temp)/'reports'/n).read_bytes();p=dest/n
  if not p.exists():
   with p.open('xb') as out:out.write(b)
  assert p.read_bytes()==b and sha(b)==hashes['reports/'+n]
  print(n,len(b),sha(b)[:16],flush=True)
print('PASS delivery',zpath.stat().st_size,sha(zpath.read_bytes()))
