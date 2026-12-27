from pathlib import Path
import sys
src=Path('peer/audit.py').read_text('utf8')
exec(compile(src[:src.index("def validate(")],'peer/audit.py','exec'))
watch=[]
for f in sorted((out/'delay').glob('*.json')):
 a=read(f);z=read(out/f.name if f.stem.startswith('y') else out/'out'/f.name)
 for field in ('accounts','trades'):
  get=lambda z:[r for r in z[field] if r['n'][0] in 'AB']
  assert get(a)==get(z)
 b=defaultdict(list)
 for r in a['trades']:
  b[r['id']].append(r)
  if r['n'][0] in 'HQK':tr.append(r)
 fills=index([r for r in tr if r['g']==f.stem and r['s']=='BTCUSDT' and r['d']==1],lambda r:(r['id'],r['entry']))
 verified=set()
 for r in a['history']:
  t=idx(r['initial']);j=idx(r['finish']);k=r['id'],r['finish']
  s=r['n'][0];sl=.0012 if r['n'].endswith('2') else .0006
  assert 0<j-t<=60 and idx(r['signal'])<t
  near(V[t,0],r['raw'])
  if r['why']=='管理持仓':
   i=fills[k];verified.add(k);assert j-t==60 and i['signal']==r['signal']
   assert M[t:j,2].min()>r['stop'] and M[j,0]>r['stop']
   assert min(M[j-1,3],M[j,0])>r['edge']
   if s=='Q':assert all(zz[0][j-1,3]>zz[0][j-61,3] for zz in bars.values())
   near(i['entryPrice'],V[j,0]*(1+sl))
   r.update(filled=i['entryPrice'],net=i['net'],moveBP=(V[j,0]/V[t,0]-1)*10000)
  elif r['why']=='失效':assert min(M[j-1,2],M[j,0])<=r['stop']
  elif r['why']=='跌回':assert j==t+60 and min(M[j-1,3],M[j,0])<=r['edge']
  elif r['why']=='不同步':assert j==t+60 and not all(zz[0][j-1,3]>zz[0][j-61,3] for zz in bars.values())
  watch.append(r)
 assert set(fills)==verified
 for r in a['accounts']:
  check(r,b[r['id']])
  if r['n'][0] in 'HQK':
   ac.append(r)
   if f.stem=='carry':month_curve(r,b[r['id']])
assert len(ac)==24 and len(monthly)==138
for nm,rows in [('延时观察',watch),('延时交易',tr),('延时账户',ac),('延时月末',monthly)]:export(nm,rows)
print('PASS delayed',len(ac),len(tr),len(watch),len(monthly))
