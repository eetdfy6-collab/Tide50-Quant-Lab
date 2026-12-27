from pathlib import Path
import sys
src=Path('peer/audit.py').read_text('utf8')
exec(compile(src[:src.index('def validate(')],'peer/audit.py','exec'))
watch=[]
for f in sorted((out/'short').glob('*.json')):
 a=read(f);z=read(out/f.name if f.stem.startswith('y') else out/'out'/f.name)
 for field in ('accounts','trades'):
  get=lambda z:[r for r in z[field] if r['n'][0] in 'AB']
  assert get(a)==get(z)
 b=defaultdict(list);fills={}
 for r in a['trades']:
  if r['n'][0] not in 'FGD':continue
  b[r['id']].append(r);tr.append(r)
  if r['d']>0:
   paths(r)
   if r['n'][0] in 'GD':
    me,peer,high,small=measure(r['s'],idx(r['signal']))
    assert me>0 and peer>0
    fee=.001 if r['n'].endswith('2') else .0005
    assert r['entryPrice']>=high or (r['goal']/r['q']+r['entryPrice']*(1+fee))/((1-fee)*(1-1.2*fee))<=high
  elif r['s']=='ETHUSDT' and r['type']=='fast':
   assert r['n'][0]=='D'
   k=r['id'],r['signal'];assert k not in fills;fills[k]=r
 seen=set();m=bars['ETHUSDT'][0]
 for r in a['history']:
  sig=idx(r['signal']);t=idx(r['initial']);j=idx(r['finish']);k=r['id'],r['signal']
  assert sig<t<sig+5
  near(m[t,0],r['initialPx']);near(m[sig-1,3],r['close'])
  near(m[sig-315:sig-15,2].min(),r['edge'])
  if r['n'][0]=='D':
   if r['why']=='到期':assert j==idx(r['end'])
   else:
    assert j-sig==6
    px=m[j,0];expected='收回' if max(m[j-2,3],px)>=r['edge'] else '不同步' if M[j-2,3]>=M[sig-1,3] else '追价' if r['close']-px>.5*r['atr'] else '价格偏离' if abs(px/r['close']-1)>.005 else '管理持仓'
    assert r['why']==expected,(r,expected)
    if expected=='管理持仓':
     seen.add(k);i=fills[k]
     assert i['entry']==r['finish']
     r.update(net=i['net'],entry=i['entryPrice'])
  else:assert t==j and r['why']=='过滤'
  watch.append(r)
 assert seen==set(fills)
 for r in a['accounts']:
  if r['n'][0] in 'FGD':
   check(r,b[r['id']]);ac.append(r)
   if f.stem=='carry':month_curve(r,b[r['id']])
assert len(ac)==168 and len(monthly)==138
for nm,rows in [('破位观察',watch),('破位交易',tr),('破位账户',ac),('破位月末',monthly)]:export(nm,rows)
print('PASS short',len(ac),len(tr),len(watch),len(monthly))
