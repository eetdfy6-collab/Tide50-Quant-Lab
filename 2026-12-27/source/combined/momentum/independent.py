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
start=tick('2023-11-01')-480;end=tick('2026-12-26')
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
 paths=[Path(k)/(coin+'.json') for k in 'momentum/hold23 janfeb march24 april24 may24 june july august fresh outside reserve'.split()]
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
 valid=np.ones(len(m),dtype=bool)
 valid[tick('2023-12-31')-start:tick('2024-01-01')-480-start]=False
 for x in (m,v):assert np.array_equal(np.isfinite(x).all(axis=1),valid)
 print('PASS',sym,int(valid.sum()),'covered OHLC rows')
 return m,v,f,warm
bars={s:price_data(s) for s in ['BTCUSDT','ETHUSDT']}
def idx(s):return tick(s)-start
@lru_cache(None)
def inputs(s,t):
 m,v,f,warm=bars[s];end=(t-15)//60*60
 if end>=1440 and np.isfinite(m[end-1440:end,1]).all():
  high=m[end-1440:end,1].max();low=m[end-1440:end,2].min()
 else:
  seq=[warm[j] if j<0 or not np.isfinite(m[j,3]) else [0,m[j:j+60,1].max(),m[j:j+60,2].min()] for j in range(end-1440,end,60)]
  high=max(j[1] for j in seq);low=min(j[2] for j in seq)
 atr=sum(max(m[j:j+15,1].max(),m[j-1,3])-min(m[j:j+15,2].min(),m[j-1,3]) for j in range(t-210,t,15))/14
 return high,low,m[t-1,3],min(.02,max(.008,2*atr/m[t-1,3])),atr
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
  h,l,c,risk,atr=inputs(s,t);near(atr,i["atr"])
  for x,y in zip((h,l,c,risk),('high','low','close','risk')):near(x,i[y])
  repeated=any(r['d']==d and r['s']==s and 0<=t-idx(r['exit'])<=60 for r in direct)
  dist=d*((h if d==1 else l)/c-1)
  crowd=0<dist<2*risk
  assert crowd==i['crowded'] and repeated==i['repeat'],i
  base=bars[s][0];peer=bars['BTCUSDT' if s=='ETHUSDT' else 'ETHUSDT'][0]
  mom=all(d*(base[t-j-1,3]-base[t-j-6,3])>0 for j in (0,5,10))
  other=d*(peer[t-1,3]-peer[t-16,3])>0
  assert i['mom']==mom and i['peer']==other
  blocked={'O':False,'H':crowd,'M':crowd and not mom,'P':crowd and not other,'C':crowd and not(mom and other),'T':False,'S':not mom}[n[0]]
  level=h if d==1 else l
  assert i['defer']==(n[0]=='T' and crowd)
  if i['defer']:
   assert t+6<idx(a['end'])
   cl=base[t+4,3];px=base[t+6,0]
   near(cl,i['cl5']);near(px,i['px6'])
   result='noBreak' if d*(cl-level)<=0 else 'lost' if d*(px-level)<=0 else 'drift' if d*(px-cl)>.5*atr else '价格偏离' if abs(px/cl-1)>.005 else '管理持仓'
   assert i['result']==result,i
   blocked=result!='管理持仓'
   assert (signal(i) in entered)==(not blocked)
   if not blocked:assert idx(next(r['entry'] for r in direct if signal(r)==signal(i)))==t+6
  assert i['blocked']==blocked
  if blocked:assert signal(i) not in entered
  if n=='O' and crowd and signal(i) in entered:
   trade=next(r for r in direct if signal(r)==signal(i))
   steps=[j for j in range(5,61,5) if t+j<=idx(a['end']) and d*(base[t+j-1,3]-level)>0]
   touch=any(d*(p-level)>=0 for p in base[t:min(t+60,idx(a['end'])),1 if d==1 else 2])
   pair=next((j for j in steps if j-5 in steps),None)
   cat='不足60分钟' if t+60>idx(a['end']) else '连续两次越过' if pair else '仅短暂越过' if steps else '触及未收过' if touch else '未触及'
   paths.append(dict(**trade,level=level,mom=mom,peer=bool(other),path=cat,first5=steps[0] if steps else '',second=pair,heldAtConfirm=(idx(trade['exit'])>t+pair if pair else None)))
def bucket(z):
 b=defaultdict(list)
 for i in z:b[i['id']].append(i)
 return b
import io,zipfile
offsets=set();off=Counter()
for p in Path('momentum/hold23/raw').glob('ETH*.zip'):
 with zipfile.ZipFile(p) as file:
  for line in file.read(file.namelist()[0]).splitlines()[1:]:
   k=int(line.split(b',')[-1])
   if start<=k//60000<=tick('2023-12-31') and k%60000:
    offsets.add(k//60000-start);off[k%60000]+=1
print('ETH offsets',off)
paths=[];stat=Counter()
for path in sorted(Path('momentum/out').glob('*.json')):
 z=read(path)
 if path.stem!='hold23':
  old=read(Path('followup/out')/path.name)
  for k in ['accounts','trades']:
   take=lambda data:[i for i in data[k] if i['n'][0] in 'OH']
   assert take(z)==take(old)
   stat['same_'+k]+=len(take(z))
 bt=bucket(z['trades']);bd=bucket(z['diag'])
 for a in z['accounts']:
  key=a['id'];check(a,bt[key],bd[key])
  near(a['eq']+.65*a['fee'],a['reb'])
  stat['accounts']+=1;stat['trades']+=len(bt[key]);stat['decisions']+=len(bd[key])
  for r in bt[key]:
   if r['s']=='ETHUSDT' and (idx(r['entry']) in offsets or idx(r['exit']) in offsets):stat['offset_conflict']+=1
assert stat['accounts']==1386 and stat['same_accounts']==380
print('PASS independent',dict(stat),'offset conflicts',stat['offset_conflict'])
out=io.StringIO(newline='');w=csv.DictWriter(out,fieldnames=paths[0].keys());w.writeheader();w.writerows(paths)
b=out.getvalue().encode('utf-8-sig');f=Path('momentum/障碍路径.csv')
if '--check' not in sys.argv:f.write_bytes(b)
assert f.read_bytes()==b
for group in ['month','hold23']:
 rows=[r for r in paths if r['g']==group]
 for k in ['path','mom','peer']:
  for v in dict.fromkeys(i[k] for i in rows):
   u=[i for i in rows if i[k]==v];print(group,k,v,len(u),sum(i['net']>0 for i in u),round(sum(i['net'] for i in u),3))
# Separate timing experiment, no new account paths, no hindsight re-entry.
def probe(r):
 s=r['s'];t=idx(r['signal']);d=r['d'];level=r['level'];m,v,f,_=bars[s]
 row={k:r[k] for k in ('g','signal','s','d','level','path','net','second')}
 if not r['second']:return dict(**row,state='无确认')
 k=t+r['second']+1
 assert k>t and k<=t+61 and d*(m[k-2,3]-level)>0 and d*(m[k-7,3]-level)>0
 if k+60>=idx(r['end']):return dict(**row,state='窗口不足')
 if d*(m[k,0]-level)<=0:return dict(**row,state='跌回或涨回')
 if d*(m[k,0]-m[k-2,3])>.5*inputs(s,t)[4] or abs(m[k,0]/m[k-2,3]-1)>.005:return dict(**row,state='偏离')
 row.update(state='计入',wait=k-t,stillOpen=idx(r['exit'])>k)
 for name,u in [('late',k),('early',idx(r['entry']))]:
  assert u+60<idx(r['end'])
  for mult in [1,2]:
   a=v[u,0];b=v[u+60,0];q=500*d/a;rate=.0005*mult;sl=.0006*mult
   entry=a*(1+d*sl);exit=b*(1-d*sl)
   carry=-sum(q*f[j]*m[j-1,3] for j in range(u-u%480+480,u+61,480))
   raw=q*(b-a);fee=abs(q)*(entry+exit)*rate;cost=abs(q)*(a+b)*sl
   net=q*(exit-entry)-fee+carry;near(net,raw-fee-cost+carry)
   row[name+str(mult)]=net
   if mult==1:row.update({name+key:val for key,val in [('Gross',raw),('Fee',fee),('Slip',cost),('Funding',carry)]})
 return row
probes=[probe(r) for r in paths]
out=io.StringIO(newline='');w=csv.DictWriter(out,fieldnames=list(dict.fromkeys(k for i in probes for k in i)));w.writeheader();w.writerows(probes)
b=out.getvalue().encode('utf-8-sig');f=Path('momentum/确认后固定一小时.csv')
if '--check' not in sys.argv:f.write_bytes(b)
assert f.read_bytes()==b
for group in ['month','hold23','其他2024','旧主样本','本月']:
 def classify(g):return g if g in ['month','hold23'] else '旧主样本' if g in ['dev','check'] else '本月' if g in ['recent','last'] else '其他2024'
 rs=[i for i in probes if classify(i['g'])==group];q=[i for i in rs if i['state']=='计入']
 print(group,dict(Counter(i['state'] for i in rs)),sum(i['stillOpen'] for i in q),'early/late/double',[(sum(i[k]>0 for i in q),round(sum(i[k] for i in q),2)) for k in ['early1','late1','late2']])
