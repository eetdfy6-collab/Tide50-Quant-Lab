"""Read back the offline research bundle. Run without -O."""
import csv, hashlib, json, subprocess, sys
from pathlib import Path
root=Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def filecheck():
    index=(root/'SHA256SUMS').read_text(encoding='utf8').splitlines()
    for row in index:
        key,name=row.split('  ',1)
        assert sha(root/name)==key,name
    print('PASS SHA256',len(index),flush=True)
def run(*args):
    subprocess.run(list(args),cwd=root,check=True)
def py(*args):
    run(sys.executable,'-B','-X','utf8',*args)
if not __debug__:raise RuntimeError('Use Python without -O')
filecheck()
py('verify_market.py')
py('check_ledger.py')
if '--all' in sys.argv:
    py('outside/pull.py','--verify')
    for period in ('--fresh','--hold','--outside'):
        for extra in ([],['--latency']):
            run('node','--max-old-space-size=5200','study.mjs','all',period,*extra)
if '--ui' in sys.argv:py('testpage.py')
def read(f):return list(csv.DictReader((root/'results'/(f+'.csv')).open(encoding='utf-8-sig')))
books={z['id']:z for z in read('账户对照')}
primary=books['all_C_base']; assert len(books)==304 and primary['count']=='137' and primary['loss']=='54'
a=read('原策略每笔亏损')
assert len([z for z in a if z['g']=='all'])==54
assert len(read('逐笔明细'))==12640 and len(read('30日重启'))==1908
v=read('开仓月份')
for name,hi in [('C',13),('X',8)]:
    w=[z for z in v if z['id']=='all_'+name+'_base' and z['full']=='1']
    assert len(w)==23 and max(int(z['count']) for z in w)==hi
t=read('差额分解')
parts=[z for z in t if z['g']=='check' and z['before']=='C' and z['after']=='L' and z['m']=='base']
assert [z['count'] for z in parts]==['19','14','48']
assert round(sum(float(z['delta']) for z in parts),2)==-195.57
print('PASS 23 full months / 54 losses / 19 gone + 14 new + 48 shared')
print('PASS Trend offline')
