from pathlib import Path
import sys
src=Path('regime/audit.py').read_text('utf8')
exec(compile(src[:src.index("def audit(")],'regime/audit.py','exec'))
counter=Counter()
for f in 'carry years y23 y24 recent month'.split():
 z=read(out/'counter'/(f+'.json'));ref=read(out/'stress'/(f+'.json'))
 for key in ('accounts','trades'):
  for n in ['U','U2','P','P2','L','L2']:
   a=[i for i in z[key] if i['n']==n];assert a==[i for i in ref[key] if i['n']==n];counter[key]+=len(a)
 decisions={}
 for i in z['decisions']:
  v=i['n'][0]
  if v not in 'KS':continue
  t=idx(i['signal']);h=t//60*60-(60 if v=='K' else 0)
  assert h==idx(i['h']) and t<idx(i['when'])
  a,b,c,own,e,current,med=measure2(i['s'],h,18 if v=='S' else 24)
  near(current,i['current']);near(med,i['median'])
  assert c==i['d96'] and (c!=-i['dir'] and current>=med)==i['yes']
  if i['yes']:decisions[i['s'],i['id'],i['when']]=i
 by=defaultdict(list)
 for i in z['trades']:
  if i['n'][0] not in 'KS':continue
  obs=decisions.pop((i['s'],i['id'],i['entry']))
  assert i['signal']==obs['signal'] and i['d']==obs['dir']
  assert idx(i['entry']) not in empty[i['s']] and idx(i['exit']) not in empty[i['s']]
  by[i['id']].append(i);tr.append(i)
 assert not decisions
 for a in z['accounts']:
  if a['n'][0] not in 'KS':continue
  check(a,by[a['id']]);ac.append(a)
 print('PASS overlap',f,flush=True)
export('反证账户',ac);export('反证交易',tr)
print('PASS final sensitivity',len(ac),len(tr),dict(counter))
