from audit import *
a2=[];t2=[];matches=0
for f in sorted((out/'out').glob('*.json')):
 z=read(out/'compare'/f.name);prev=read(f)
 for k in ['trades','accounts']:
  same=lambda w:[r for r in w[k] if r['n'][0] in 'DV']
  assert same(z)==same(prev)
  if k=='accounts':matches+=len(same(z))
 assert z['trials']==prev['trials']
 byid=defaultdict(list)
 for r in z['trades']:
  n=r['n'][0]
  if n in 'DV':continue
  assert n in 'FLAT'
  if r['s']=='ETHUSDT' and r['d']==1:
   assert not(n in 'FAT' and r['type']=='fast')
   assert not(n in 'LAT' and r['type']=='breakout')
  if r['type']=='tap':assert n=='T'
  assert r['why']!='提前止盈'
  trace(r);t2.append(r);byid[r['id']].append(r)
 for a in z['accounts']:
  if a['n'][0] in 'DV':continue
  check(a,byid[a['id']]);a2.append(a)
assert matches==308 and len(a2)==616 and stat['offset']==stat['badFill']==stat['gapWatch']==0
export('追加账户',a2);export('追加逐单',t2)
print('PASS additional',matches,len(a2),len(t2),len(ac)+len(a2),len(tr)+len(t2))
