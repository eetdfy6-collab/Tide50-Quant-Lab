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
start=tick('2023-09-02' if partial else '2023-07-04')-480;end=tick('2026-12-26')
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
 paths.append(Path('edgeLong/holdOct')/(coin+'.json'))
 if not partial:paths.append(Path('tap/holdNew')/(coin+'.json'))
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
out=Path('tap')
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
 if not trend(t//60*60)[0]:return
 e=M[t-300:t,1].max();c=M[t+4,3];prior=M[t-1,3]
 if max(M[t,0],prior)>=e or M[t:t+5,1].max()<e or c>e:return
 x=M[t-210:t].reshape(14,15,4);prev=M[t-211:t-1:15,3]
 a=(np.maximum(x[:,:,1].max(1),prev)-np.minimum(x[:,:,2].min(1),prev)).mean()
 if not .0033<=a/prior<=.015 or c<e-a:return
 return e,c,a,bool(c>=e-.25*a),volume[t:t+5].sum()
def label(t,limit,e,a):
 if t+60>limit:return '窗口不足'
 for h,l in M[t:t+60,1:3]:
  if h>=e+a and l<=e-a:return '同分钟'
  if h>=e+a:return '先上'
  if l<=e-a:return '先下'
 return '均未触发'
def fixed(t,limit):
 if t+60>=limit:return None
 x,y=V[t,0],V[t+60,0];q=500/x
 return q*(y*.9994*.9995-x*1.0006*1.0005)-sum(q*F[k]*M[k-1,3] for k in range(t-t%480+480,t+61,480))
def index(z,key):
 b={key(i):i for i in z};assert len(b)==len(z)
 return b
offs=set()
for p in Path('tap/holdNew/raw').glob('ETH*.zip'):
 with ZipFile(p) as z:
  for b in z.read(z.namelist()[0]).splitlines()[1:]:
   k=int(b.split(b',')[-1])
   if start<=k//60000<=tick('2023-09-02') and k%60000:offs.add(k//60000-start)
ac=[];tr=[];ev=[];att=[];stat=Counter()
for f in sorted((out/'out').glob('*.json')):
 if partial and f.stem=='holdNew':continue
 z=read(f)
 alt=read(out/'age'/f.name)
 assert alt['events']==z['events']
 for k in ['accounts','trades','attempts']:
  sel0=lambda x:[r for r in x[k] if r['n'][0] in 'DF']
  assert sel0(z)==sel0(alt)
  z[k].extend(i for i in alt[k] if i['n'][0] in 'ABI')
 if f.stem!='holdNew':
  for old,names in [('out','HD'),('extra','J')]:
   ori=read(Path('edgeLong',old,f.name))
   for field in ('accounts','trades'):
    sel=lambda a:[r for r in a[field] if r['n'][0] in names]
    assert sel(z)==sel(ori)
    stat['matched'+field]+=len(sel(z))
 bt=defaultdict(list)
 for r in z['trades']:
  bt[r['id']].append(r)
  if r['s']=='ETHUSDT' and (idx(r['entry']) in offs or idx(r['exit']) in offs):stat['offsetConflict']+=1
  if r['d']==1 and r['s']=='BTCUSDT' and r['type'] in ('breakout','fast'):assert r['n'][0]=='H'
 shots=index([r for r in z['trades'] if r['type']=='tap'],lambda x:(x['id'],x['setup']))
 logs=index(z['attempts'],lambda x:(x['id'],x['at']))
 events=index(z['events'],lambda x:(x['g'],x['time']))
 expected=set();allgates=set();fills=set()
 for a in z['accounts']:
  check(a,bt[a['id']]);near(a['eq']+.65*a['fee'],a['reb'])
  if a['n']!='H':continue
  prev=-9999;limit=idx(a['end'])
  for t in range(idx(a['start']),limit,15):
   u=find(t)
   if u is None or t-prev<60:continue
   prev=t;e,c,atr,sh,vol=u
   key=(a['g'],on(t+5));expected.add(key)
   i=events[key]
   for k,v in zip(['edge','close','atr','shallow','vol'],u):near(float(i[k]),float(v))
   second=M[t+9,3];v2=volume[t+5:t+10].sum()
   up=second>c;dry=v2<vol;back=second>e
   lastHit=int(np.where(M[t-300:t,1]==e)[0][-1]);gap=300-lastHit
   row=dict(**i,priorGapMin=gap,minuteTouch=1+int(np.where(M[t:t+5,1]>=e)[0][0]),depth=(e-c)/atr,second=second,vol2=v2,up=bool(up),dry=bool(dry),back=bool(back),label5=label(t+5,limit,e,atr),label10=label(t+10,limit,e,atr),first60=fixed(t+6,limit),late60=fixed(t+11,limit),firstGross=500*(V[t+66,0]/V[t+6,0]-1) if t+66<limit else None,lateGross=500*(V[t+71,0]/V[t+11,0]-1) if t+71<limit else None)
   row.update(move6=label(t+6,limit,M[t+6,0],atr),move11=label(t+11,limit,M[t+11,0],atr),firstPct=100*(M[t+6,0]/e-1),lastPct=100*(M[t+11,0]/e-1))
   gates={'R':True,'S':sh,'F':not sh,'A':not sh and gap>=30,'B':not sh and gap>=60,'I':not sh and gap>=120,'P':sh and up,'V':sh and up and dry,'C':sh and back}
   for n,go in gates.items():
    if not go:continue
    late=n in 'PVC';j=t+(11 if late else 6);cl=second if late else c;px=M[j,0]
    price=(px>c and px<=e+.5*atr and (n!='C' or px>e)) if late else (e-atr<=px<=e and (px>=e-.25*atr)==sh)
    for suffix in ('','2'):
     nm=n+suffix;pk=(a['id'][:-1]+nm,key[1]);allgates.add(pk)
     l=logs[pk];assert idx(l['t'])==j and l['priceOK']==price
     near(l['px'],px)
     ok=not l['busy'] and price and px-cl<=.5*atr and abs(px/cl-1)<=.005
     filled=l['outcome']=='管理持仓'
     assert filled==(pk in shots) and (filled==ok or (ok and l['outcome']=='可用余额或数量受限')),l
     row[nm+'状态']=l['outcome']
     if filled:
      r=shots[pk];fills.add(pk)
      assert idx(r['entry'])==j and idx(r['signal'])==j-1 and r['d']==1 and r['s']=='BTCUSDT'
      row[nm+'净额']=r['net']
   ev.append(row)
 assert expected==set(events) and allgates==set(logs) and fills==set(shots)
 print('PASS',f.stem,len(events),len(logs),len(shots),flush=True)
 ac+=z['accounts'];tr+=z['trades'];att+=z['attempts']
print('PASS independent',len(ac),len(tr),len(ev),len(att),len(offs),dict(stat))
if not partial:assert len(ac)==107*24 and stat['matchedaccounts']==103*6 and stat['offsetConflict']==0
for k,rows in [('全部候选',ev),('开仓复核',att),('逐期余额',ac),('交易账本',tr)]:export(k,rows)
