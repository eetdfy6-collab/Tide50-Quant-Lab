from pathlib import Path
import sys
# Use the previously checked price loader and independent ledger checker in an isolated namespace.
base=Path('room/lib.py').read_text('utf8')
base=base.replace("exec(compile(src,",r"""src=src.replace("end=tick('2026-12-26')","end=tick('2026-12-27 18:00')").replace(' valid=np.ones(len(m)'," z=read(Path('peer')/(coin+'.json'));put(z['start']//60000,z['m'],z['deals'],z['f'])\n valid=np.ones(len(m)")
exec(compile(src,""")
exec(compile(base,'room/lib.py','exec'))
out=Path('peer')
codes='AXYZPLNBTEJCWR'
days=read(out/'days.json')
steps=[idx(f'{2025+j//12}-{1+j%12:02d}-01') for j in range(24)]
ev=[];logs=[];ac=[];tr=[];monthly=[];miss=[];cnt=Counter();alltries=[]
def month_curve(a,b):
 prev=100.
 for h,j in zip(steps,steps[1:]):
  held=0;balance=100.;entries=0;wins=0;closed=0
  for r in b:
   t=idx(r['entry']);u=idx(r['exit'])
   if t>=j:continue
   entries+=int(t>=h)
   if u<j or u==j==steps[-1]:
    balance+=r['net'];closed+=int(u>=h);wins+=int(u>=h and r['net']>0);continue
   held+=1
   m,_,rates,_=bars[r['s']];q=r['q'];fee=.001 if a['n'].endswith('2') else .0005
   balance+=q*(m[j-1,3]-r['entryPrice'])-abs(q)*fee*r['entryPrice']
   for k in range(t-t%480+480,j,480):balance-=q*rates[k]*m[k-1,3]
  monthly.append(dict(方案=a['n'],月份=on(h)[:7],月初权益=prev,开单=entries,平单=closed,盈利平单=wins,月末权益=balance,变动=balance-prev,留仓=held))
  prev=balance
 near(balance,a['eq'])
 assert sum(i['开单'] for i in monthly if i['方案']==a['n'])==a['count']
@lru_cache(None)
def ceiling(s,j):
 m,_,_,warm=bars[s];h=j//60*60
 return max(m[k:k+60,1].max() if k>=0 and np.isfinite(m[k,0]) else warm[k][1] for k in range(h-1440,h,60))
@lru_cache(None)
def measure(s,j):
 m=bars[s][0];other=bars['ETHUSDT' if s=='BTCUSDT' else 'BTCUSDT'][0]
 ret=lambda x:x[j-1,3]/x[j-61,3]-1.
 width=lambda x:m[x-30:x,1].max()-m[x-30:x,2].min()
 return ret(m),ret(other),ceiling(s,j),bool(width(j-5)<=width(j-35))
def gate(i):
 s=i['s'];j=idx(i['bar']);t=idx(i['t']);assert j<t
 me,peer,high,small=measure(s,j)
 f=.001 if i['n'].endswith('2') else .0005
 q=i['q'];entry=bars[s][1][t,0]*(1+1.2*f)
 goal=max(4.,q*entry*.008)
 target=(goal/q+entry*(1+f))/((1-1.2*f)*(1-f))
 for a,b in [(me,'self'),(peer,'peer'),(high,'high'),(entry,'entry'),(goal,'goal'),(target,'target')]:near(a,i[b])
 sync=me>0 and peer>0;lead=me>0 and me>=peer;space=entry>=high or target<=high
 assert (sync,lead,space,small)==tuple(i[k] for k in ['sync','lead','space','narrow'])
 n=i['n'][0];tap=i['kind']=='tap'
 if tap:
  assert n in 'TJECRW' and j+1==t
  valid={'T':True,'J':sync and space,'E':True,'C':small,'W':sync and space and small,'R':sync and space and small}[n]
 else:
  valid={'X':s!='BTCUSDT','Y':s!='ETHUSDT','Z':False,'P':sync,'B':sync and space,'N':space,'L':lead}.get(n,True)
 assert bool(valid)==(i['status']=='pass'),i
def paths(r):
 s=r['s'];m,v,fees,_=bars[s];j,t,u=idx(r['signal']),idx(r['entry']),idx(r['exit'])
 assert t not in off[s] and u not in off[s]
 fee=.001 if r['n'].endswith('2') else .0005
 assert r['d']==1 and r['type'] in ('pullback','tap','retest')
 if r['type']=='tap':assert s=='BTCUSDT' and r['n'][0] in 'TEJCWR'
 if r['type']=='retest':assert t-j in (6,11,16)
 near(r['goal'],max(4.,r['margin']*.8));near(r['fixed'],5*r['net']/r['margin'])
 q=r['q'];step=.0001 if s=='BTCUSDT' else .001
 near(math.floor(5*r['eq']/(step*r['entryPrice'])+1e-10)*step,q)
 tape=v[t+1:u+1,0].copy()
 if u==idx(r['end']):tape[-1]=v[u-1,3]
 carry=np.zeros(u-t)
 for k in range(t-t%480+480,u+1,480):carry[k-t-1]-=q*fees[k]*m[k-1,3]
 y=q*((1-1.2*fee)*(1-fee)*tape-(1+fee)*r['entryPrice'])+np.cumsum(carry)
 near(y[-1],r['net'])
 r.update(peakNet=float(y.max()),ever=bool(y.max()>=r['goal']),worst=float(y.min()),peakTime=on(t+1+int(y.argmax())))
def validate(z,f):
 ts=index([i for i in z['tests'] if i['status']=='pass'],lambda i:(i['id'],i['s'],i['t']))
 for i in z['tests']:gate(i)
 by=defaultdict(list);seen=set()
 events=index(z['trials'],lambda i:i['at'])
 logsTap=index(z['attempts'],lambda i:(i['id'],i['at']))
 for r in z['trades']:
  by[r['id']].append(r)
  if r['d']<0:continue
  paths(r)
  k=(r['id'],r['s'],r['entry']);l=ts[k];seen.add(k)
  assert l['bar']==r['signal'] and l['kind']==r['type']
  near(l['q'],r['q']);near(l['goal'],r['goal'])
  r.update({x:l[x] for x in ['self','peer','sync','lead','target','space','high','narrow']})
  if r['type']=='tap':
   p=events[r['signal']];r['above']=p['close']>p['edge']
   assert logsTap[r['id'],r['signal']]['outcome']=='管理持仓'
   assert r['n'][0] in 'ER' or 'V' in p['arms']
 assert seen==set(ts)
 known=set();tries=set()
 for a in z['accounts']:
  b=by[a['id']];check(a,b)
  assert a['low']>0 and sum(idx(r['exit'])-idx(r['entry']) for r in b)==a['held']+a['dual']
  if a['g']=='carry':month_curve(a,b)
  if a['n']!='A':continue
  for t,first,e,atr,formed,k,dep,prior,active,_ in sequence(idx(a['start']),idx(a['end'])):
   if k!=2 or not active:continue
   key=on(t+5);known.add(key);i=events[key];c=M[t+4,3]
   vol=volume[t:t+5].sum();med=np.median(volume[t-100:t].reshape(20,5).sum(axis=1))
   eff=(c-M[t-1,3])/atr*med/vol;use=vol>=med and eff>=.25
   assert ('V' in i['arms'])==use and idx(i['first'])==first+5 and idx(i['formed'])==formed
   for x,y in [(e,'edge'),(atr,'atr'),(c,'close'),(vol,'vol'),(med,'med'),(eff,'eff')]:near(i[y],x)
   for n in ('ER' if not use else 'ERTJCW'):
    for suffix in ('','2'):
     who=a['id'][:-1]+n+suffix;pk=who,key;tries.add(pk)
     l=logsTap[pk];assert l['t']==on(t+6);near(M[t+6,0],l['px'])
     assert bool(abs(M[t+6,0]-e)<=atr/4)==l['priceOK']
     if l['outcome']=='管理持仓':assert (who,'BTCUSDT',l['t']) in ts
 assert known==set(events) and tries==set(logsTap)
 ac.extend(z['accounts']);tr.extend(z['trades']);ev.extend(z['trials']);logs.extend(z['tests']);alltries.extend(z['attempts'])
 print('PASS',f.stem,len(z['accounts']),len(z['trades']),len(events),len(z['tests']),flush=True)
for f in sorted((out/'out').glob('*.json'))+[out/'y23.json',out/'y24.json']:
 z=read(f)
 if f.stem not in ('next','y23','y24'):
  prev=read('guard/carry/month.json' if f.stem=='carry' else Path('guard/compare')/f.name)
  assert prev['trials']==z['trials']
  for k in ('accounts','trades'):
   for n in ('A','A2','T','T2'):
    sel=lambda z:[i for i in z[k] if i['n']==n]
    assert sel(z)==sel(prev)
    cnt[k]+=len(sel(z))
 validate(z,f)
assert len(ac)==76*28 and cnt['accounts']==292 and cnt['trades']==2746
print('PASS main',len(ac),len(tr),len(ev),len(logs),len(alltries),cnt,flush=True)
z=read(out/'miss.json');by=defaultdict(list)
for r in z['trades']:by[r['id']].append(r)
for a in z['accounts']:
 n,ind,suf=a['n'].split('_');dt=days[int(ind)] if int(ind)<len(days) else None
 b=by[a['id']]
 assert all(r['d']<0 or r['signal'][:10]!=dt for r in b)
 check(a,b)
 if dt is None:
  match=next(i for i in ac if i['g']=='carry' and i['n']==n+suf);near(a['eq'],match['eq']);near(a['dd'],match['dd'])
 miss.append(dict(规则=n+suf,跳过日期=dt or '无',期末=a['eq'],净变动=a['net'],最大回撤=a['dd'],开仓=a['count'],盈利=a['win']))
assert len(miss)==4*(len(days)+1)
for name,rows in [('账户',ac),('逐笔',tr),('双币过滤',logs),('二试信号',ev),('二试成交检查',alltries),('逐月权益',monthly),('逐日漏单',miss)]:export(name,rows)
print('PASS omission',len(miss),len(z['trades']))
print('PASS audit',len(ac),len(tr),len(ev),len(monthly))
