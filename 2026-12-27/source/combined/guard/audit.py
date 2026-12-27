from lib import *
names='DEVSKCPGBskcpgbUZ'
ac=[];tr=[];ev=[];att=[];stat=Counter();empty={s:set() for s in bars};gaps=[]
for path in ['room/jan']+(['guard/nov'] if extra else []):
 for s in bars:
  z=read(Path(path)/(s[:3]+'.json'))
  missing=[z['start']//60000-start+j for j,v in enumerate(z['deals']) if not v[4]]
  empty[s].update(missing)
  from itertools import groupby
  for _,g in groupby(enumerate(missing),lambda t:t[1]-t[0]):
   h=[j for i,j in g];gaps.append(dict(s=s,first=on(min(h)),last=on(max(h)),n=len(h)))
def trace(r):
 t,u=idx(r['entry']),idx(r['exit']);m,v,rates,_=bars[r['s']]
 end=idx(r['end']);q=r['q'];d=r['d'];s=r['s']
 tape=v[t+1:u+1,0].copy()
 if u==end:tape[-1]=v[u-1,3]
 f=.001 if r['n'].endswith('2') else .0005;sl=1.2*f
 flow=np.zeros(u-t)
 for j in range(t-t%480+480,u+1,480):flow[j-t-1]-=q*rates[j]*m[j-1,3]
 raw=tape*(1-d*sl)
 pn=q*(raw-r['entryPrice'])-abs(q)*f*(r['entryPrice']+raw)+np.cumsum(flow)
 near(pn[-1],r['net']);peak=np.maximum.accumulate(pn)
 goal=max(4,.8*r['margin']);near(goal,r['goal'])
 a=r['n'][0];active=a in 'UZ' or r['type']=='tap' and a.upper() in 'PGB'
 ok=(pn>=goal)
 if a.upper()!='P':ok &= peak-pn>=.25*goal
 pair=ok[1:]&ok[:-1]
 if active:assert not pair[:-1].any(),r
 if r['why']=='提前止盈':
  assert active and pair[-1] and r['net']>=goal-1e-7 and u<end
  stat['early']+=1
 gap=bool(any(t<=x<=min(u,end-1) for x in empty[s]))
 bad=(t in empty[s] or min(u,end-1) in empty[s])
 if r['g']!='winter':assert not bad
 stat['badFill']+=int(bad)
 if r['g']=='winter' and active and gap:stat['gapWatch']+=1
 stat['offset']+=int(t in off[s] or u in off[s])
 r.update(peak=float(peak[-1]),ever=bool(peak[-1]>=goal),minNet=float(min(pn)),gap=gap,zeroFill=bad,minutes=u-t,atPeak=on(t+1+int(np.argmax(pn))))
for f in sorted((out/'out').glob('*.json')):
 z=read(f);byid=defaultdict(list)
 if f.stem!='winter':
  orig=read(Path('room/out')/f.name)
  for k in ('accounts','trades'):
   for n in 'DEV':
    for suffix in ('','2'):
     sel=lambda a:[r for r in a[k] if r['n']==n+suffix]
     assert sel(z)==sel(orig)
     stat[k]+=len(sel(z))
  assert z['trials']==orig['trials']
 for r in z['trades']:
  byid[r['id']].append(r);trace(r)
  assert r['s']!='BTCUSDT' or r['d']==-1 or r['type'] not in ('breakout','fast'),r
 shots=index([r for r in z['trades'] if r['type']=='tap'],lambda x:(x['id'],x['setup']))
 logs=index(z['attempts'],lambda x:(x['id'],x['at']))
 events=index(z['trials'],lambda x:x['at'])
 seen=set();used=set();fills=set()
 for a in z['accounts']:
  orders=byid[a['id']]
  check(a,orders);near(a['eq']+.65*a['fee'],a['reb'])
  assert sum(i['minutes'] for i in orders)==a['held']+a['dual'] and a['low']>0
  if a['n']!='D':continue
  lo,hi=idx(a['start']),idx(a['end'])
  for t,first,e,atr,formed,k,dep,prior,active,_ in sequence(lo,hi):
   if k!=2 or not active:continue
   key=on(t+5);i=events[key];seen.add(key);c=M[t+4,3]
   assert idx(i['first'])==first+5 and idx(i['formed'])==formed
   vol=volume[t:t+5].sum();med=np.median(volume[t-100:t].reshape(20,5).sum(axis=1))
   eff=(c-M[t-1,3])/atr*med/vol;gate=vol>=med and eff>=.25
   assert ('V' in i['arms'])==gate
   for x,y in [(e,'edge'),(atr,'atr'),(c,'close'),(vol,'vol'),(med,'med'),(eff,'eff')]:near(i[y],x)
   stp=(math.floor(M[first+5:t+5,2].min()/.1+1e-7)-1)/10
   j=t+6;px=M[j,0];dist=min(.02,max(.008,2*atr/c))
   i.update(structural=stp,dist=dist,mark=px,passV=bool(gate))
   for n in names:
    if n in 'DZ' or (n in 'VU' or n.islower()) and not gate:continue
    for suffix in ('','2'):
     pk=(a['id'][:-1]+n+suffix,key)
     l=logs[pk];used.add(pk);assert idx(l['t'])==j
     near(l['px'],px);price=e-atr/4<=px<=e+atr/4;assert price==l['priceOK']
     entry=V[j,0]*(1+(.0012 if suffix else .0006));old=math.ceil(entry*(1-dist)/.1)*.1
     stop={'S':stp,'C':max(old,stp),'B':stp,'K':math.ceil(c*(1-dist)/.1)*.1}.get(n.upper(),old)
     exp='管理持仓'
     if l['busy']:exp='busy'
     elif not price or px-c>.5*atr:exp='price'
     elif abs(px/c-1)>.005:exp='价格偏离'
     elif n.upper() in 'SCKB':
      if stop>=min(px,entry):exp='invalid'
      elif stop<entry*.98-1.e-7:exp='wide'
     assert l['outcome']==exp,(l,exp)
     assert (pk in shots)==(exp=='管理持仓')
     if pk in shots:
      fills.add(pk);r=shots[pk]
      assert idx(r['entry'])==j and idx(r['signal'])==j-1 and r['d']==1 and r['s']=='BTCUSDT'
      near(stop,r['stop']);near(entry,r['entryPrice']);near(r['take'],math.floor(entry*(1+2*dist)/.1)*.1)
      near(r['q'],math.floor(r['eq']*5/(entry*.0001)+1e-10)*.0001)
      r.update(oldStop=old,structure=stp,dist=dist,passV=bool(gate))
 assert seen==set(events) and used==set(logs) and fills==set(shots)
 print('PASS',f.stem,len(z['accounts']),len(z['trades']),len(events),len(logs),flush=True)
 ac+=z['accounts'];tr+=z['trades'];ev+=z['trials'];att+=z['attempts']
assert len(ac)==len({a['id'] for a in ac})==34*(72+(len(read(out/'nov/warm.json')['dates']) if extra else 0)) and stat['accounts']==432
for r in gaps:
 r.update(touches=sum(i['s']==r['s'] and i['entry']<=r['last'] and i['exit']>=r['first'] for i in tr),fills=sum(i['s']==r['s'] and (r['first']<=i['entry']<=r['last'] or r['first']<=i['exit']<=r['last']) for i in tr))
for a in ac:
 a['strict']=not any(i['n']>=5 and i['first']<a['end'] and i['last']>=a['start'] for i in gaps) if a['g']=='winter' else ''
print('PASS audit',len(ac),len(tr),len(ev),len(att),dict(stat))
if extra:
 flags=read(out/'nov/warm.json')['flags']
 dates=read(out/'nov/warm.json')['dates']
 for a in ac:
  if a['g']=='winter':
   assert idx(a['start'])>=6000 and a['strict'] and not any(tick(a['start'])-6000<=ts//60000<tick(a['end']) for s,ts,w in flags)
 assert stat['badFill']==stat['offset']==stat['gapWatch']==0
 export('异常明细',[{'币':s,'时间':on(ts//60000-start),'原因':why} for s,ts,why in flags])
 for k,rows in [('逐期账户',ac),('完整逐单',tr),('候选',ev),('开仓核对',att),('零成交检查',gaps)]:export(k,rows)
