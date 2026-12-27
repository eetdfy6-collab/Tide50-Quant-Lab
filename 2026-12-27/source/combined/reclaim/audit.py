from pathlib import Path
import sys
src=Path('peer/audit.py').read_text('utf8')
exec(compile(src[:src.index("def validate(")],'peer/audit.py','exec'))
out=Path('reclaim')
src=Path('peer/draw.py').read_text('utf8')
exec(compile(src[src.index('def draw('):src.index('data=[];detail=[]')],'peer/draw.py','exec'))
import random
def eth(r):return r['s']=='ETHUSDT' and r['d']==-1 and r['type'] in ('fast','breakout')
def fast(r):return eth(r) and r['type']=='fast'
def key(r):return (r['signal'],r['s'],r['d'],r['setup'],r['type'])
def mapper(a):
 d={key(r):r for r in a}
 assert len(d)==len(a)
 return d
def edge(r):
 t=idx(r['signal']);stop=t-(15 if r['type']=='fast' else 30)
 low=em[stop-300:stop,2].min()
 assert em[t-1,3]<low and (r['type']=='fast' or em[t-16,3]<low)
 return float(low)
def first(r,steps):
 i,u,t=map(idx,(r['entry'],r['exit'],r['signal']))
 level=edge(r)
 for k in steps:
  j=t+k+1
  if j>=u:break
  assert j>i
  if em[j-2,3]>=level and em[j,0]>=level:return k,j
 return 0,None
def price(r,j):
 f=.001 if r['n'].endswith('2') else .0005
 i,q=idx(r['entry']),r['q'];exit=evx[j,0]*(1+1.2*f)
 assert q<0 and j>i and j not in zeros['ETHUSDT']
 return q*(exit-r['entryPrice'])+q*f*(r['entryPrice']+exit)-q*sum(ef[h]*em[h-1,3] for h in range(i-i%480+480,j+1,480))
def volcheck(i):
 t=idx(i['signal']);finish=t-15;first=finish-25*60
 assert idx(i['initial'])>t
 if i['scale']==None:
  assert first<0 or not np.isfinite(em[first:finish]).all()
  return False
 assert first>=0
 seq=em[first:finish].reshape(25,60,4)
 p=(seq[:,:,1].max(axis=1)-seq[:,:,2].min(axis=1))/seq[:,0,0]
 near(p[-1],i['scale'][0]);near(np.median(p[:24]),i['scale'][1])
 return bool(p[-1]<=np.median(p[:24]))
em,evx,ef,ew=bars['ETHUSDT'];zeros=defaultdict(set)
for s in bars:
 z=read(Path('room/jan',s[:3]+'.json'))
 zeros[s]={z['start']//60000-start+j for j,row in enumerate(z['deals']) if row[4]==0}
notes=[];raw=[];contrib=[];paired=[];real=[];curve=[];vlogs=[];joins=[];counter=Counter()
glist=['carry','y23','y24','recent','next','month']
for g in glist:
 z=read(out/'out'/(g+'.json'));prev=read(Path('peer/short')/(g+'.json'))
 for k in ['trades','accounts']:
  choose=lambda x:[r for r in x[k] if r['n'][0] in 'ABGD']
  assert choose(z)==choose(prev);counter[k]+=len(choose(z))
 obs={}
 for i in z['vols']:
  passed=volcheck(i)
  k=i['id'],i['signal'];assert k not in obs;obs[k]=passed
  vlogs.append(dict(样本=g,账户=i['id'],信号=i['signal'],原执行时间=i['initial'],近一小时振幅=i['scale'] and i['scale'][0],前24小时中位=i['scale'] and i['scale'][1],通过=passed))
 seen=set();by=defaultdict(list)
 for r in z['trades']:
  s=r['s'];n=r['n'];v=n[0];t,i,u=map(idx,(r['signal'],r['entry'],r['exit']))
  assert i not in zeros[s] and (u if u<idx(r['end']) else u-1) not in zeros[s]
  step=.001 if s=='ETHUSDT' else .0001
  near(abs(r['q']),step*math.floor(5*r['eq']/(r['entryPrice']*step)+1e-10))
  near(r['goal'],max(4,.8*r['margin']));near(r['fixed'],5*r['net']/r['margin'])
  if r['d']==1 and v in 'MUS':
   me,peer,high,_=measure(s,t)
   f=.001 if n.endswith('2') else .0005
   assert min(me,peer)>0 and (r['entryPrice']>=high or (r['goal']/r['q']+r['entryPrice']*(1+f))/((1-f)*(1-1.2*f))<=high)
  if fast(r) and v=='S':
   k=r['id'],r['signal'];assert obs[k];seen.add(k)
  if fast(r) and v in 'MU':
   times=(5,10,15) if v=='M' else (5,)
   assert i-t in (1,2,3,4)
   assert first(r,times)[1] is None
   if r['why']=='收回前低':
    assert u-t-1 in times and min(em[u-2,3],em[u,0])>=edge(r)
    near(price(r,u),r['net'])
    counter['exits']+=1
  else:assert r['why']!='收回前低'
  by[r['id']].append(r);tr.append(r)
 assert seen=={k for k in obs if obs[k]}
 for a in z['accounts']:
  v=a['n'][0];b=by[a['id']];ac.append(a)
  if v in 'MUS':
   check(a,b);counter['new']+=len(b)
   # Exposure is measured immediately after each minute's decisions.
   vec=np.zeros(int(a['samples'])+1,dtype=int);t0=idx(a['start'])
   for _r in b:
    vec[idx(_r['entry'])-t0]+=1;vec[idx(_r['exit'])-t0]-=1
   active=np.cumsum(vec)
   assert active.min()==0 and active.max()<=2 and (active>0).sum()==a['held'] and (active>1).sum()==a['dual']
  if g=='carry':month_curve(a,b)
  if g in ('carry','y23','y24') and v in 'BMUS':
   d,q=draw(a,b);curve.append(d);contrib.extend(q)
  if g not in ('carry','y23','y24','recent'):continue
  if v in 'MUS':
   original=mapper(by[a['id'].rsplit('_',1)[0]+'_B'+a['n'][1:]]);now=mapper(b)
   net=lambda s,k:s[k]['net'] if k in s else 0
   groups=defaultdict(list)
   for k in sorted(set(original)|set(now)):
    old=original.get(k);new=now.get(k);r=old or new
    why='新增' if not old else '取消' if not new else '改时' if old['entry']!=new['entry'] or old['exit']!=new['exit'] else '同刻'
    amt=net(now,k)-net(original,k)
    groups[why].append(amt)
    joins.append(dict(区间=g,版本=a['n'],变化=why,币种=r['s'],方向=r['d'],类型=r['type'],信号=r['signal'],原入=old and old['entry'],原出=old and old['exit'],新入=new and new['entry'],新出=new and new['exit'],原净=old and old['net'],新净=new and new['net'],影响=amt))
   vals=dict(区间=g,版本=a['n'])
   for k in ('新增','取消','改时','同刻'):
    vals[k+'数']=len(groups[k]);vals[k+'影响']=sum(groups[k])
   vals['总差']=sum(sum(i) for i in groups.values());near(vals['总差'],a['eq']-100-sum(i['net'] for i in original.values()))
   paired.append(vals)
  if v!='B':continue
  for r in b:
   if not eth(r):continue
   k,j=first(r,[5,10,15]);new=price(r,j) if k else r['net'];diff=new-r['net']
   typ='快速' if fast(r) else '普通'
   row=dict(区间=g,成本='双倍' if a['n']=='B2' else '常规',类型=typ,信号=r['signal'],前低=edge(r),入场=r['entry'],原退出时间=r['exit'],原退出=r['why'],原净=r['net'],原保证金=r['margin'],首次收回=k or None,判定收盘=k and em[j-2,3] or None,复核标记=k and em[j,0] or None,假设平仓=on(j) if k else None,同手数新净=new,同手数改善=diff,折5U改善=5*diff/r['margin'])
   if k and fast(r):
    for name in (['M','U'] if k==5 else ['M']):
     target=by[r['id'].rsplit('_',1)[0]+'_'+name+a['n'][1:]]
     counterpart=mapper(target).get(key(r))
     if counterpart and counterpart['entry']==r['entry']:
      assert counterpart['exit']==on(j) and counterpart['why']=='收回前低'
      near(counterpart['fixed'],new*5/r['margin']);counter['pairs']+=1
   raw.append(row)
 print('PASS window',g,len(z['accounts']),len(z['trades']),len(obs),flush=True)
assert len(ac)==392 and len(monthly)==322 and len(set(a['id'] for a in ac))==392
for fn,data in [('账户核对',ac),('所有交易',tr),('月末权益',monthly),('原手数对照',raw),('换单影响',paired),('换单明细',joins),('波动过滤',vlogs),('峰谷',curve),('峰谷明细',contrib)]:export(fn,data)
print('PASS ledger',len(ac),len(tr),len(raw),len(joins),dict(counter))
