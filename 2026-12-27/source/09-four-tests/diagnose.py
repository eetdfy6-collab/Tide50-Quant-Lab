from stats import *
def perm(rows,group,passfn,get):
 d=defaultdict(list)
 for r in rows:d[group(r)].append(r)
 take=[(v,sum(passfn(i) for i in v)) for v in d.values()]
 rng=random.Random(20261227);values=[]
 real=sum(get(r) for r in rows if passfn(r))
 for _ in range(5000):
  v=sum(get(r) for cells,n in take for r in rng.sample(cells,n))
  values.append(v)
 return dict(selected=sum(n for _,n in take),value=real,random=mean(values),pct=sum(v>=real-1e-7 for v in values)/50)
tests=[];damage=[];tradeoff=[];recovery=[]
for g in ['dev','check','main','early','may24','recent','last']:
 a=pick(tr,g,'A');x=pick(tr,g,'X')
 index=keyed(a);candidates=subset(a)
 m={idof(i):i for i in pick(mom,g,'A') if i['at5']}
 reach=[r for r in where(a,type='fast') if idof(r) in m]
 group=lambda i:(i['g'],i['s'],i['d'])
 for n in ['Q','U']:
  t=perm(candidates,group,lambda r:quality[idof(r)]['pass'+n],lambda r:r['fixed'])
  tests.append(dict(g=g,n=n,**t))
 if reach:
  e=perm(reach,group,lambda r:m[idof(r)]['weak5'],lambda r:(m[idof(r)]['onT']-r['net'])*5/r['margin'])
  tests.append(dict(g=g,n='M',**e))
 for n in ['L','Y']:
  after=keyed(subset(pick(tr,g,n)))
  matched=[k for k in after if k in index]
  if not matched:continue
  before=[index[k] for k in matched];late=[after[k] for k in matched]
  drag=sum(500*r['d']*(after[key(r)]['entryPrice']/r['entryPrice']-1) for r in before)
  tradeoff.append(dict(g=g,n=n,count=len(matched),original=amount(before),after=amount(late),orig500=amount(before,'fixed'),late500=amount(late,'fixed'),drag500=drag,
    lessBest=amount(late)-max(r['net'] for r in late),best=max(r['net'] for r in late),priceWorse=sum(r['d']*(after[key(r)]['entryPrice']-r['entryPrice'])>0 for r in before)))
 for b,n in [('X','G'),('A','H')]:
  ref=keyed(pick(tr,g,b));variant=keyed(pick(tr,g,n))
  old=where(pick(blocks,g,n))
  loc={(r['start'],r['s'],r['signal'],r['dir']) for r in old}
  removed=[ref[k] for k in ref if k not in variant]
  direct=[r for r in removed if (r['start'],r['s'],r['signal'],r['d']) in loc]
  cherry=[r for r in ref.values() if key(r) not in index]
  prev=[r for r in cherry if key(r) in variant]
  orig=[r for r in cherry if key(r) not in variant]
  damage.append(dict(g=g,n=n,blocks=len(old),lost=len(removed),intersect=len(direct),interWin=win(direct),interNet=amount(direct),earlyExtra=len(cherry),filtered=len(orig),filterNet=amount(orig),left=len(prev),leftNet=amount(prev)))
  if n=='G' and g in ['dev','check']:
   for r in cherry:
    k=key(r)
    recovery.append(dict(g=g,s=r['s'],d=r['d'],signal=r['signal'],entry=r['entry'],type=r['type'],net=r['net'],blocked=(r['start'],r['s'],r['signal'],r['d']) in loc,still=k in variant,Gnet=variant[k]['net'] if k in variant else None))
output('同组等量随机对照',tests)
output('等确认的代价',tradeoff)
output('重开与原信号交集',damage)
output('早收后新增30笔核对',recovery)
assert len(recovery)==30
assert len(where(recovery,g='check'))==18
assert all(not all(ranks[g,n+c]['delta']>1e-7 and ranks[g,n+c]['worstChange']>=-1e-7 for g in ['dev','check'] for c in ['','2']) for n in names if n!='A')
print('PASS re-entry 30 / 11 alternatives failed joint time-cost gate')
if __name__=='__main__' and not check:
 for rows in [tests,tradeoff,damage]:
  for r in rows:
   if r['g'] in ['main','dev','check']: print(*(round(v,3) if type(v)==float else v for v in r.values()))
