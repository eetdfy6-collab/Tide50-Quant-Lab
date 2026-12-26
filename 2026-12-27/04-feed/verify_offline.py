"""Offline checks for the portable public quote-adapter and phone panel package."""
import csv,json,hashlib,sys,subprocess
from pathlib import Path
from datetime import datetime
root=Path(__file__).resolve().parent
if not __debug__:raise RuntimeError('Please run without -O')
def check():
    files=(root/'SHA256SUMS').read_text('utf8').splitlines()
    for line in files:
        s,p=line.split('  ',1)
        assert hashlib.sha256((root/p).read_bytes()).hexdigest()==s,p
    print('PASS archive hashes',len(files),flush=True)
def run(*args):subprocess.run(args,cwd=root,check=True)
check()
for f in ('adaptive.mjs','candidate.mjs','engine.mjs','fast.mjs','test.mjs'):
    assert (root/'original'/f).read_bytes()==(root/'updated'/f).read_bytes()
for f in ('market.mjs','dashboard.html'):
    assert (root/'original'/f).read_bytes()!=(root/'updated'/f).read_bytes()
for t in ('updated/test.mjs','test-feed.mjs','stress.mjs'):run('node',t)
if '--ui' in sys.argv:run(sys.executable,'-B','-X','utf8','check_page.py')
rows=list(csv.DictReader((root/'BTC云端取价对比.csv').open(encoding='utf-8-sig')))
a,b=[[r for r in rows if r['阶段']==stage] for stage in ('升级前','升级后')]
assert len(a)==len(b)>0
for x,y in zip(rows,rows[1:]):
  assert int(y['采样序号'])==int(x['采样序号'])+1
  assert datetime.fromisoformat(x['北京时间'])<datetime.fromisoformat(y['北京时间'])
for r in b:
  if r['有有效成交价']=='1':
   assert r['来源'] in ['ticker','trades','history'] and 0<=int(r['采样时数据年龄毫秒'])<30000
  else:assert r['来源']=='缺失'
def hits(li):return sum(int(r['有有效成交价']) for r in li)
print('PASS matched BTC samples',len(a),'old OK',hits(a),'new OK',hits(b),'backup',sum(r['来源'] in ['trades','history'] for r in b),flush=True)
check()
