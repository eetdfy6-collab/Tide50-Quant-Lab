import os,sys,subprocess,hashlib,json
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
if not __debug__:raise ValueError('enable assertions')
def run(*args):
 p=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,encoding='utf8',errors='replace')
 if p.returncode:print(p.stdout);p.check_returncode()
 for s in p.stdout.splitlines():
  if s.startswith('PASS') and not s.startswith('PASS continuity'):print(s)
py=[sys.executable,'-B','-X','utf8']
if Path('SHA256SUMS').is_file():
 lines=Path('SHA256SUMS').read_text('utf8').splitlines()
 for l in lines:
  h,n=l.split('  ',1);assert hashlib.sha256(Path(n).read_bytes()).hexdigest()==h,n
 print('PASS SHA256',len(lines))
run(*py,'build.py');run(*py,'extra.py')
run(*py,'janfeb/collect.py','--verify')
import zipfile,datetime
f=next(Path('janfeb/raw').glob('ETH*01.zip'))
with zipfile.ZipFile(f) as z:
 t=[int(i.split(b',')[-1]) for i in z.read(z.namelist()[0]).splitlines()[1:]]
ts=[datetime.datetime.fromtimestamp(i//60000*60,datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M') for i in t if i%60000]
assert len(ts)==49
for path in Path('out').glob('*janfeb*'):
 a=json.loads(path.read_bytes())
 assert not any(i['s']=='ETHUSDT' and (i['entry'] in ts or i['exit'] in ts) for i in a['trades'])
print('PASS 49 offset minutes without ETH entry or exit')
for coin in ['BTC','ETH']:
 u,v=[json.loads(Path(f'{name}/{coin}.json').read_bytes()) for name in ['janfeb','march24']]
 assert u['end']==v['start']+480*60000
 for k in ['m','deals']:assert u[k][-480:]==v[k][:480]
 assert u['f'][-2:]==v['f'][:2]
 print('PASS',coin,len(u['m']),'validated minutes',len(u['f']),'rates, March overlap')
if '--all' in sys.argv:
 for k in 'fresh month march24 april24 may24 june24 july august sept outside hold janfeb'.split():
  for s in ['strength','extra']:run('node','--max-old-space-size=5500',s+'.mjs','all','--'+k)
run(*py,'measure.py','--check')
run(*py,'page.py','--check')
print('PASS offline review')
