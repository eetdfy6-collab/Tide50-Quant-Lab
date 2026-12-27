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
partial='--partial' in sys.argv
start=tick('2023-11-01' if partial else '2023-09-02')-480;end=tick('2026-12-26')
def price_data(sym):
 coin=sym[:3]
 m=np.full((end-start,4),np.nan);v=m.copy();f={};warm={};vol=np.full(end-start,np.nan)
 def put(t,marks,deals,fees,pre=None):
  j=t-start;n=min(len(marks),len(m)-j)
  assert len(marks)==len(deals)
  for a,z in [(m,marks),(v,deals)]:
   b=np.array(z[:n],dtype=float)[:,:4];u=a[j:j+n];both=np.isfinite(u)
   if both.any():assert np.allclose(b[both],u[both],rtol=0,atol=1e-7)
   u[:]=b
  if sym=='BTCUSDT':
   vv=np.array([p[4] for p in deals[:n]])
   mask=~np.isfinite(vol[j:j+n])
   vol[j:j+n][mask]=vv[mask]
  for ts,r in fees:
   assert ts%60000==0
   k=ts//60000-start
   if k in f:near(f[k],r)
   f[k]=r
  for idx,p in enumerate(pre or []):warm[j+480-(100-idx)*60]=p
 paths=[Path(k)/(coin+'.json') for k in 'momentum/hold23 janfeb march24 april24 may24 june july august fresh outside reserve'.split()]
 if not partial:paths.append(Path('edgeLong/holdOct')/(coin+'.json'))
 paths.extend(p for p in Path('prior').rglob(coin+'.json') if 'wave100' not in p.parts)
 for p in sorted(paths):
  z=read(p);put(z['start']//60000,z['m'],z['deals'],z['f'],z.get('warm'))
 base=next(Path('prior').rglob('wave100'))
 for t,a,b in [('2026-07-01','marks/'+coin,'tape/'+coin),('2026-08-01','aug/'+coin+'-marks','aug/'+coin+'-tape'),('2026-09-01','inputs/sep-'+coin,'inputs/sep-'+coin)]:
  z=read(base/(a+'.json'));u=read(base/(b+'.json'))
  put(tick(t)-480,z['m'],u['deals'],u['f'])
 z=read(base/('inputs/main-'+coin+'.json'));u=read(base/('prior/'+coin+'.json'))
 t=tick('2026-10-01');assert all(a[0]==(t+j)*60000 for j,a in enumerate(u))
 put(t,z['m'],[a[1:6] for a in u],z['f'])
 valid=np.ones(len(m),dtype=bool)
 valid[tick('2023-12-31')-start:tick('2024-01-01')-480-start]=False
 for x in (m,v):assert np.array_equal(np.isfinite(x).all(axis=1),valid)
 print('PASS',sym,int(valid.sum()),'covered OHLC rows')
 if sym=='BTCUSDT':
  assert np.isfinite(vol[valid]).all()
  global volume
  volume=vol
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

from zipfile import ZipFile
import io
out=Path('edgeLong')
def export(file,rows):
 f=out/(file+'.csv');s=io.StringIO(newline='')
 w=csv.DictWriter(s,fieldnames=list(dict.fromkeys(k for row in rows for k in row)))
 w.writeheader();w.writerows(rows);b=s.getvalue().encode('utf-8-sig')
 if '--check' not in sys.argv:f.write_bytes(b)
 assert f.read_bytes()==b
M,V,F,WH=bars['BTCUSDT']
def on(t):return datetime.fromtimestamp((t+start)*60,timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M')
@lru_cache(None)
def hour(j):
 if j<0 or not np.isfinite(M[j,3]):return WH[j]
 return [M[j,0],M[j:j+60,1].max(),M[j:j+60,2].min(),M[j+59,3]]
@lru_cache(None)
def trend(h):
 z=[hour(j) for j in range(h-6000,h,60)]
 hi=max(i[1] for i in z[-24:]);lo=min(i[2] for i in z[-24:])
 ma=[z[0][3]]
 for row in z[1:]:ma.append(ma[-1]+2/21*(row[3]-ma[-1]))
 return z[-1][3]>max(lo+.65*(hi-lo),ma[-1]) and ma[-1]>ma[-4],hi
def volumeRatio(t,span):
 data=volume[t-300:t].reshape(20,15).sum(1)
 return float(volume[t:t+span].sum()*15/span/np.median(data))
@lru_cache(None)
def find(t):
 ok,hi=trend(t//60*60)
 if not ok:return
 edge=M[t-300:t,1].max();cl=M[t+4,3];top=M[t:t+5,1].max();w=top-M[t:t+5,2].min()
 if w<=0 or top-cl>.25*w:return
 x=M[t-210:t].reshape(14,15,4);prev=M[t-211:t-1:15,3]
 atr=(np.maximum(x[:,:,1].max(1),prev)-np.minimum(x[:,:,2].min(1),prev)).mean()
 if not .0033<=atr/cl<=.015 or w>3*atr or cl<edge-.25*atr or cl>edge+atr:return
 if hi>cl and hi/cl-1<2*min(.02,max(.008,2*atr/cl)):return
 ratio=volumeRatio(t,5)
 if ratio<1.5:return
 return edge,cl,atr,ratio,cl<=edge,top>=edge
def gross_path(t,limit):
 ans={}
 for k in (15,30,60):
  if t+k>=limit:continue
  a=V[t,0];b=V[t+k,0];q=500/a
  fee=.0005*q*(1.0006*a+.9994*b)
  fund=-sum(q*F[j]*M[j-1,3] for j in range(t-t%480+480,t+k+1,480))
  ans['gross'+str(k)]=q*(b-a)
  ans['net'+str(k)]=q*(b*.9994-a*1.0006)-fee+fund
  ans['mfePct'+str(k)]=100*(M[t:t+k,1].max()/a-1)
  ans['maePct'+str(k)]=100*(M[t:t+k,2].min()/a-1)
 return ans
def entry_ok(p,t,late=False):
 mark=M[t,0];c=M[t-2,3];e=p['edge'];a=p['atr']
 return bool((e-.25*a<=mark<=e if p['pre'] else mark>e) and (not late or c>e) and mark-c<=.5*a and abs(mark/c-1)<=.005)
def bucket(z):
 b=defaultdict(list)
 for i in z:b[i['id']].append(i)
 return b
off=set()
for p in Path('edgeLong/holdOct/raw').glob('ETH*.zip'):
 with ZipFile(p) as z:
  for b in z.read(z.namelist()[0]).splitlines()[1:]:
   k=int(b.split(b',')[-1])
   if start<=k//60000<=tick('2023-11-01') and k%60000:off.add(k//60000-start)
stat=Counter();longs=[];cand=[];ac=[];tr=[];dec=[]
for f in sorted((out/'out').glob('*.json')):
 if partial and f.stem=='holdOct':continue
 z=read(f)
 extra=read(out/'extra'/f.name)
 assert extra['probes']==z['probes']
 for k in ['accounts','trades','diag']:
  base=lambda tab:[r for r in tab[k] if r['n'][0] in 'HB']
  assert base(extra)==base(z)
  z[k].extend(r for r in extra[k] if r['n'][0] in 'JUXY')
 bt=bucket(z['trades'])
 if f.stem!='holdOct':
  old=read(Path('momentum/out')/f.name)
  for k in ['accounts','trades']:
   sel=lambda r:[i for i in r[k] if i['n'] in ('H','H2')]
   assert sel(z)==sel(old)
   stat['same_'+k]+=len(sel(z))
 probes={(r['g'],r['time']):r for r in z['probes']}
 actual={(r['g'],r['signal']):r for r in z['directs']}
 assert len(probes)==len(z['probes'])
 expected={}
 for a in z['accounts']:
  name=a['n'][0];q=bt[a['id']];check(a,q);near(a['reb'],a['eq']+.65*a['fee'])
  if a['n']=='H':
   for t in range(idx(a['start']),idx(a['end']),15):
    row=find(t)
    if row:expected[(a['g'],on(t+5))]=row
  for r in q:
   t=idx(r['entry']);u=idx(r['exit']);j=idx(r['signal'])
   if r['s']=='ETHUSDT' and (t in off or u in off):stat['offsetConflicts']+=1
   if r['s']!='BTCUSDT' or r['d']!=1:continue
   assert name!='N'
   if name=='X' or (name=='Y' and r['type']=='breakout'):assert u-t<=60
   if r['why']=='一小时退出':assert u-t==60 and name in 'XY'
   dr=r['type'] in ('fast','breakout')
   if dr:
    assert name in 'HGLXY'
    b=actual[(r['g'],r['signal'])];near(b['ratio'],volumeRatio(j-15,15))
    assert name!='G' or b['ratio']>=3
   if r['type'] in ('pre','probe'):
    p=probes[(r['g'],r['setup'])]
    assert name in 'EVWBJU' and (name in 'BJU')==p['pre'] and (name!='V' or p['ratio']>=3)
    assert t==j+1==idx(r['setup'])+(11 if name=='W' else 1)
    assert entry_ok(p,t,name=='W')
    if name in 'JU':assert (name=='J')==(M[t-6:t,1].max()>=p['edge'])
    stat['newFills']+=1
   if a['n']=='H':
    v=dict(**r,**gross_path(t,idx(a['end'])),minutes=u-t)
    limit=min(t+60,idx(a['end']))
    v['fixedGross']=r['gross']*500/(abs(r['q'])*r['entryRaw'])
    v['fixedNet']=r['net']*500/(abs(r['q'])*r['entryRaw'])
    v['actualBy60']=v['fixedNet'] if u<=t+60 else v.get('net60')
    v['priceRisePctNeeded']=100*((1.0006*1.0005+r['goal']/r['q']/r['entryRaw'])/(.9994*.9995)-1)
    v['goalTouched60']=bool(V[t:limit,1].max()>=r['entryRaw']*(1+v['priceRisePctNeeded']/100))
    v['takeTouched60']=bool(M[t:limit,1].max()>=r['take'])
    v['maxFirstHour']=float(100*(V[t:limit,1].max()/V[t,0]-1))
    v['recoveredBy60']=bool(u<=t+60 and v.get('net60',-1)>0)
    if dr:
     v.update(ratio=b['ratio'],edge=b['edge'],atr=b['atr'],advanceATR=(b['close']-b['edge'])/b['atr'],under15=bool(M[j:j+15,3].min()<=b['edge']) if j+15<=idx(a['end']) else None,under60=bool(M[j:j+60,3].min()<=b['edge']) if j+60<=idx(a['end']) else None)
    longs.append(v)
 assert set(probes)==set(expected),(f,len(probes),len(expected),list(set(probes)^set(expected))[:4])
 for key,p in probes.items():
  for x,y in zip(expected[key],('edge','close','atr','ratio','pre','touch')):near(float(x),float(p[y]))
  t=idx(p['time'])+1;limit=idx(p['end'])
  v=dict(**p,**gross_path(t,limit),canEnter=entry_ok(p,t),above15=bool(M[t+8,3]>p['edge']),touchThroughEntry=bool(M[t-6:t,1].max()>=p['edge']),highBeforeEntry=M[t-6:t,1].max(),entryMark=M[t,0])
  if not p['pre'] and t+10<limit:
   v.update(canWait=entry_ok(p,t+10,True),**{'late'+k:val for k,val in gross_path(t+10,limit).items()})
  cand.append(v)
 ac+=z['accounts'];tr+=z['trades'];dec+=z['diag']
 print('PASS',f.stem,len(z['accounts']),len(z['trades']),len(expected),flush=True)
for k in ('breakout','fast','all'):
 group=[i for i in longs if i['g']=='month' and (k=='all' or i['type']==k)]
 print('PATH',k,len(group),sum(i['goalTouched60'] for i in group),sum(i['takeTouched60']for i in group),sum(i['minutes']<=60 for i in group),*[round(sum(i[j]for i in group),3)for j in ['fixedGross','fixedNet','actualBy60','net60']],round(st.median(i['priceRisePctNeeded']for i in group),3),round(st.median(i['maxFirstHour'] for i in group),3))
print('PASS audit',len(ac),len(tr),len(dec),len(cand),len(off),dict(stat))
assert sum(i['g']=='month' for i in longs)==117
assert abs(sum(i['net'] for i in longs if i['g']=='month')+161.6873)<.001
if not partial:assert len(ac)==103*26 and stat['same_accounts']==198
assert not stat['offsetConflicts'],stat
for k,z in [('基准BTC多单',longs),('五分钟全候选',cand),('逐期余额',ac),('全部交易',tr)]:export(k,z)
