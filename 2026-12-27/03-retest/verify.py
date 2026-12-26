"""No network calls. Optional full replays also use local data only."""
from pathlib import Path
import hashlib,subprocess,sys,json,math,csv
root=Path(__file__).resolve().parent
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(*args):subprocess.run(args,cwd=root,check=True)
def py(*args):run(sys.executable,'-B','-X','utf8',*args)
def read(p):return json.loads((root/p).read_bytes())
def entries(f):return list(csv.DictReader((root/'results'/f).open(encoding='utf-8-sig')))
def verify():
 idx=(root/'SHA256SUMS').read_text(encoding='utf8').splitlines()
 for line in idx:
    s,f=line.split('  ',1)
    assert sha(root/f)==s,f
 print('PASS SHA256',len(idx),flush=True)
if not __debug__:raise ValueError('run without -O')
verify()
py('independent.py')
py('fresh/verify_september.py','--outside','outside','--raw')
data=read('out/combined.json')
assert len(data['accounts'])==1210
assert len(entries('首次失守重放.csv'))==110
assert len(entries('原版210笔回踩.csv'))==210
assert len(entries('全部成交.csv'))==15128
assert len(entries('首次失守交易.csv'))==1680
assert len(entries('等量随机对照.csv'))==14
assert len(data['trades'])==2369
ref=[a for a in data['ledger'] if a['g'] in ['dev','check']]
passed=[a for a in ref if a['Y']]
assert len(passed)==40 and sum(a['tag60']=='follow' and a['minutes60']==15 for a in passed)==17
assert sum(data['diagnosis'][a['key']+'|Y']['label']=='follow' for a in passed)==11
assert sum(a['tag60']=='lost' and a['minutes60']==15 for a in ref)==62
assert sum(a['liveVolume']==False for a in ref)==184
# Independent normal-equation residuals. Only reference dev trades enter the training vector.
f={v['key']:v for v in read('out/main-features.json')}
model=read('out/model.json')
x=[];res=[]
for a in ref:
 q=f[a['key']];v=[1]+[max(-3,min(3,(z-u)/sd)) for z,u,sd in zip(q['vec'],model['mean'],model['sd'])]
 pred=sum(c*b for c,b in zip(v,model['w']))
 assert abs(pred-q['score'])<1e-8
 if a['g']=='dev':x.append(v);res.append(pred-a['fixed'])
assert len(x)==121
for j in range(12):
 assert abs(sum(z[j]*r for z,r in zip(x,res))/121+(.1*model['w'][j] if j else 0))<1e-8
print('PASS train 121 / time check 89 / 40 matched later signals / 11 continued after confirmation',flush=True)
if '--all' in sys.argv:
 for program in ('measure.mjs','wait.mjs','invalid.mjs'):
  for group in ('--fresh','--outside','--hold','--sept'):run('node','--max-old-space-size=5500',program,'all',group)
 for p in ('analyse.py','post.py','compare.py','page.py'):py(p)
if '--ui' in sys.argv:py('ui.py')
verify()
print('PASS 1320 runs / 16808 simulated rows incl. repeated tests / 210 original retests')
