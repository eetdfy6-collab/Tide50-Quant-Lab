from pathlib import Path
import math,json,sys,os,hashlib,csv,statistics as st
from collections import defaultdict,Counter
from datetime import datetime,timezone,timedelta
from functools import lru_cache
import numpy as np
os.chdir(Path(__file__).resolve().parent.parent)
if not __debug__:raise RuntimeError()
def read(p):return json.loads(Path(p).read_bytes().decode('utf-8-sig'))
def near(x,y):assert abs(x-y)<1e-6,(x,y)
@lru_cache(None)
def tick(s):return int(datetime.fromisoformat(s).replace(tzinfo=timezone(timedelta(hours=8))).timestamp()/60)
start=tick('2024-01-01')-480;end=tick('2026-12-26')
def price_data(sym):
 coin=sym[:3]
 m=np.full((end-start,4),np.nan);v=m.copy();f={};warm={}
 def put(t,marks,deals,fees,pre=None):
  j=t-start;n=min(len(marks),len(m)-j)
  assert len(marks)==len(deals)
  for a,z in [(m,marks),(v,deals)]:
   b=np.array(z[:n],dtype=float)[:,:4];u=a[j:j+n];both=np.isfinite(u)
   if both.any():assert np.allclose(b[both],u[both],rtol=0,atol=1e-7)
   u[:]=b
  for ts,r in fees:
   assert ts%60000==0
   k=ts//60000-start
   if k in f:near(f[k],r)
   f[k]=r
  for idx,p in enumerate(pre or []):warm[j+480-(100-idx)*60]=p
 paths=[Path(k)/(coin+'.json') for k in 'janfeb march24 april24 may24 june july august fresh outside reserve'.split()]
 paths.extend(p for p in Path('prior').rglob(coin+'.json') if 'wave100' not in p.parts)
 for p in sorted(paths):
  z=read(p);put(z['start']//60000,z['m'],z['deals'],z['f'],z.get('warm'))
 base=next(Path('prior').rglob('wave100'))
 for t,a,b in [('2026-07-01','marks/'+coin,'tape/'+coin),('2026-08-01','aug/'+coin+'-marks','aug/'+coin+'-tape'),('2026-09-01','inputs/sep-'+coin,'inputs/sep-'+coin)]:
  z=read(base/(a+'.json'));u=read(base/(b+'.json'))
  put(tick(t)-480,z['m'],u['deals'],u['f'])
 z=read(base/('inputs/main-'+coin+'.json'));u=read(base/('prior/'+coin+'.json'))
 t=tick('2026-10-01');assert all(a[0]==(t+j)*60000 for j,a in enumerate(u))
 put(t,z['m'],[a[1:5] for a in u],z['f'])
 assert np.isfinite(m).all() and np.isfinite(v).all()
 print('PASS',sym,len(m),'continuous OHLC rows')
 return m,v,f,warm
bars={s:price_data(s) for s in ['BTCUSDT','ETHUSDT']}
def idx(s):return tick(s)-start
@lru_cache(None)
def inputs(s,t):
 m,v,f,warm=bars[s];end=(t-15)//60*60
 high=m[end-1440:end,1].max() if end>=1440 else max(warm[j][1] for j in range(end-1440,end,60))
 low=m[end-1440:end,2].min() if end>=1440 else min(warm[j][2] for j in range(end-1440,end,60))
 atr=sum(max(m[j:j+15,1].max(),m[j-1,3])-min(m[j:j+15,2].min(),m[j-1,3]) for j in range(t-210,t,15))/14
 return high,low,m[t-1,3],min(.02,max(.008,2*atr/m[t-1,3]))
def check_equity(a,z):
 n=idx(a['end'])-idx(a['start']);start_i=idx(a['start'])
 realized=np.zeros(n+1);floating=np.zeros(n+1);opens=defaultdict(list);eps=1.e-6
 for r in z:
  t,u=idx(r['entry']),idx(r['exit'])
  m,_,rates,_=bars[r['s']];q=r['q']
  i=t-start_i;j=u-start_i
  fee=.001 if a['n'].endswith('2') else .0005
  realized[i]-=abs(q)*r['entryPrice']*fee
  realized[j]+=q*(r['exitPrice']-r['entryPrice'])-abs(q)*r['exitPrice']*fee
  floating[i:j]+=q*(m[t:u,0]-r['entryPrice'])
  for k in range(t-t%480+480,u+1,480):realized[k-start_i]-=q*rates[k]*m[k-1,3]
  opens[i].append(r)
 after=100+np.cumsum(realized)+floating
 near(after[-1],a['eq'])
 # At entry, the known account equity is after exits and before the next ticket.
 for i,seq in opens.items():
  order=sorted(seq,key=lambda r:(r['s']!='BTCUSDT'))
  bal=after[i]
  for r in reversed(order):
   bal-=r['q']*(bars[r['s']][0][i+start_i,0]-r['entryPrice'])-abs(r['q'])*r['entryPrice']*fee
   near(bal,r['eq'])
 before=after.copy()
 for i,seq in opens.items():before[i]=max(r['eq'] for r in seq)
 for r in z:
  u=idx(r['exit']);j=u-start_i
  if j==n:continue
  q=r['q'];px=bars[r['s']][0][u,0]
  before[j]+=q*(px-r['exitPrice'])+abs(q)*r['exitPrice']*fee
 # Match the engine's post-exit/pre-entry and post-entry sampling, including final expiry.
 series=np.stack([before,after,after,after],axis=1)
 for i,seq in opens.items():
  for k,r in enumerate(sorted(seq,key=lambda r:(r['s']!='BTCUSDT'))):series[i,1+k]=r['eq']
 line=series.ravel();dd=100*(1-line/np.maximum.accumulate(line))
 near(line.min(),a['low']);near(dd.max(),a['dd'])
def check(a,z,diag=None):
 check_equity(a,z)
 n=a['n'];m=2 if n.endswith('2') else 1;fee=.0005*m;sl=.0006*m
 assert a['count']==len(z)
 total=0;wins=0;clock={};paid=0;slip=0;fund=0
 for r in sorted(z,key=lambda i:i['entry']):
  s=r['s'];marks,tape,fees,warm=bars[s];t,u=idx(r['entry']),idx(r['exit'])
  assert idx(a['start'])<idx(r['signal'])<t<u<=idx(a['end']) and clock.get(s,-1)<=t
  clock[s]=u
  d,q=r['d'],r['q'];assert d*q>0
  first=tape[t,0];last=tape[u,0] if u<idx(a['end']) else tape[u-1,3]
  entry=first*(1+d*sl);exit=last*(1-d*sl)
  p=fee*abs(q)*(entry+exit);carry=0.
  for k in range(t-t%480+480,u+1,480):carry-=q*fees[k]*marks[k-1,3]
  near(r['entryPrice'],entry);near(r['exitPrice'],exit);near(r['fee'],p);near(r['fund'],carry)
  cost=abs(q)*sl*(first+last);near(cost,r['slip'])
  value=q*(last-first)-cost-p+carry;near(value,r['net']);total+=value;wins+=int(value>0)
  paid+=p;slip+=cost;fund+=carry
  near(abs(q)*entry/100,r['margin']);assert r['margin']<=.05*r['eq']+1e-7
  if r['why']=='主动止盈':assert value>=max(4,.8*r['margin'])-1e-7
 near(100+total,a['eq']);near(paid,a['fee']);near(slip,a['slip']);near(fund,a['fund']);assert wins==a['win']
 if diag is None:return
 def signal(r):return (r['s'],r['signal'])
 isdirect=lambda r:r['type'] in ('fast','breakout')
 direct=[r for r in z if isdirect(r)]
 assert len(set(map(signal,diag)))==len(diag)
 entered=set(map(signal,direct));assert entered<=set(map(signal,diag))
 for i in diag:
  t=idx(i['signal']);s=i['s'];d=i['d']
  assert 1<=idx(i['at'])-t<=4
  h,l,c,risk=inputs(s,t)
  for x,y in zip((h,l,c,risk),('high','low','close','risk')):near(x,i[y])
  repeated=any(r['d']==d and r['s']==s and 0<=t-idx(r['exit'])<=60 for r in direct)
  dist=d*((h if d==1 else l)/c-1)
  crowd=0<dist<2*risk
  assert crowd==i['crowded'] and repeated==i['repeat'],i
  blocked={'D':repeated,'H':crowd,'F':i['kind']=='fast','B':i['kind']=='breakout','O':False}[n[0]]
  assert i['blocked']==blocked
  if blocked:assert signal(i) not in entered
def bucket(z):
 b=defaultdict(list)
 for i in z:b[i['id']].append(i)
 return b
old=[];new=[];stat=Counter()
for path in sorted(Path('followup/out').glob('*.json')):
 z=read(path);q=read('out/extra_'+path.name);p=read('out/'+path.name)
 for k in ['accounts','trades']:
  assert [i for i in z[k] if i['n'][0]=='O']==[i for i in q[k] if i['n'][0]=='O']
 for x,kind in [(p,'previous'),(q,'previous'),(z,'new')]:
  bt=bucket(x['trades']);bd=bucket(x.get('diag',[]))
  for a in x['accounts']:
   if x is q and a['n'][0]=='Y':continue
   key=a['id'];check(a,bt[key],bd[key] if kind=='new' else None)
   stat[kind+'Accounts']+=1;stat[kind+'Trades']+=len(bt[key]);stat['checks']+=len(bd[key])
   (old if kind=='previous' else new).append(a)
assert len(old)==1900 and len(new)==950
print('PASS independent price/fees/funding, timings and filters',dict(stat))
def sel(data,n,g):return [a for a in data if a['n']==n and a['g'] in g]
for n,eq in [('O',92.54656635),('Y',87.637190)]:
 z=sel(old,n,['month']);value=st.mean(a['eq'] for a in z);assert round(value,2)==round(eq,2)
 print('previous',n,len(z),'mean',value,'median',st.median(a['eq'] for a in z),'profitable',sum(a['eq']>100 for a in z))
z=read('out/main.json')
key=lambda r:(r['start'],r['s'],r['signal'])
a={key(i):i for i in z['trades'] if i['n']=='A' and i.get('origin')=='fast' and i['g'] in ['dev','check']}
y={key(i):i for i in z['trades'] if i['n']=='Y' and i.get('origin')=='fast' and i['g'] in ['dev','check']}
assert len(a)==102 and len(y)==17 and y.keys()<=a.keys()
missed=[a[k]['net'] for k in a if k not in y]
assert len(missed)==85 and sum(i>0 for i in missed)==27 and round(sum(missed),2)==-235.65
print('PASS prior matched misses',len(missed),round(sum(missed),2))
