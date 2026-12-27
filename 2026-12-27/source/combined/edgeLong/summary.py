from pathlib import Path
import os,json,csv,sys,io,random,statistics as st
from collections import defaultdict,Counter
os.chdir(Path(__file__).resolve().parent)
if not __debug__:raise RuntimeError()
def export(k,z):
 b=io.StringIO(newline='');w=csv.DictWriter(b,fieldnames=list(dict.fromkeys(n for i in z for n in i)))
 w.writeheader();w.writerows(z);f=Path(k+'.csv');c=b.getvalue().encode('utf-8-sig')
 if '--check' not in sys.argv:f.write_bytes(c)
 assert f.read_bytes()==c
def read(k):
 def num(x):
  if x in ('True','False'):return x=='True'
  if not x:return None
  try:return float(x)
  except ValueError:return x
 with open(k+'.csv',encoding='utf-8-sig') as f:return [{k:num(v) for k,v in i.items()}for i in csv.DictReader(f)]
ac,tr,cand,btc=map(read,['逐期余额','全部交易','五分钟全候选','基准BTC多单'])
def tot(z,k='net'):return sum(i[k] for i in z)
def win(z,k='net'):return sum(i[k]>0 for i in z)
def group(i):return i['g'] if i['g'] in ('month','dev','check','recent','last','hold23','holdOct') else '2024'
def key(i):return i['g'],i['start'],i['setup']
def sub(z,g):return [i for i in z if group(i)==g]
for n in 'EVWBJU':
 filled={key(i):i for i in tr if i['n']==n and i['type'] in ('probe','pre')}
 for c in cand:
  k=c['g'],c['start'],c['time']
  c[n+'fill']=k in filled
  c[n+'net']=filled[k]['net'] if k in filled else None
for i in cand:
 if i['pre']:i['state']='成交' if i['Bfill'] else '价格未过复核' if not i['canEnter'] else '账户状态未允许'
 else:i['state']='越界候选'
export('全部提前信号核对',cand)
res=[];details=[];paths=[];port=[]
for g in ['month','dev','check','2024','hold23','holdOct','recent','last']:
 a=sub(ac,g);t=sub(tr,g);c=sub(cand,g);b=sub(btc,g)
 if not a:continue
 for m in ['','2']:
  by={n:sorted([i for i in a if i['n']==n+m],key=lambda i:i['start']) for n in 'HNDGLEVWBJUXY'}
  for n,p in by.items():
   q=[i for i in t if i['n']==n+m]
   assert [i['start']for i in p]==[i['start']for i in by['H']]
   assert len(q)==tot(p,'count') and win(q)==tot(p,'win')
   assert abs(tot(q)-tot(p,'net'))<1e-5
   x=[i for i in q if i['s']=='BTCUSDT' and i['d']==1]
   y=[i for i in x if i['type'] in ('probe','pre')]
   row=dict(group=g,n=n+m,windows=len(p),mean=st.mean(i['eq'] for i in p),median=st.median(i['eq']for i in p),worst=min(i['eq']for i in p),dd=max(i['dd']for i in p),profits=win(p),reb65=st.mean(i['reb'] for i in p),reb60=st.mean(i['eq']+.6*i['fee']for i in p),maxCount=max(i['count']for i in p),hit40=sum(i['count']>=40 for i in p),hit75=sum(i['count']>0 and i['win']*4>=3*i['count']for i in p),exposure=tot(p,'held')/tot(p,'samples')*100,omitBest=(tot(p,'eq')-max(i['eq']for i in p))/(len(p)-1) if len(p)>1 else None,trades=len(q),wins=win(q),winPct=100*win(q)/len(q) if q else None,avgNet=tot(q)/len(q) if q else None,net=tot(q),btcLong=len(x),btcNet=tot(x),entries=len(y),entryWins=win(y),entryNet=tot(y),entryGross=tot(y,'gross'),entryFee=tot(y,'fee'),entrySlip=tot(y,'slip'),entryFund=tot(y,'fund'),dropBest=tot(y)-max((i['net'] for i in y),default=0))
   for base in 'HDN':
    ds=[i['eq']-j['eq'] for i,j in zip(p,by[base])]
    row['vs'+base]=st.mean(ds);row['better'+base]=sum(i>1e-7 for i in ds);row['worse'+base]=sum(i< -1e-7 for i in ds)
    if g=='month':
     rng=random.Random(20261227);v=sorted(sum(rng.choices(ds,k=len(ds)))/len(ds) for _ in range(5000))
     row['lo'+base]=v[124];row['hi'+base]=v[4874]
   res.append(row)
   if g=='month' and not m:print(n,*[round(row[k],2) for k in 'mean median worst dd trades winPct profits omitBest reb65 entryNet vsD loD hiD'.split()])
 for typ,f in [('全部',lambda i:True),('普通突破',lambda i:i['type']=='breakout'),('普通量比不足3',lambda i:i['type']=='breakout' and i['ratio']<3),('普通量比至少3',lambda i:i['type']=='breakout' and i['ratio']>=3),('快速突破',lambda i:i['type']=='fast'),('直接',lambda i:i['edge'] is not None),('60分钟内收回',lambda i:i['under60']==True),('60分钟未收回',lambda i:i['under60']==False),('回踩等',lambda i:i['edge'] is None)]:
  z=[i for i in b if f(i)]
  if not z:continue
  row=dict(group=g,kind=typ,count=len(z),grossWin=win(z,'gross'),wins=win(z),stops=sum(i['why']=='止损'for i in z),**{k:tot(z,k)for k in ('gross','fee','slip','fund','net')})
  for k in ('15','30','60'):
   u=[i for i in z if i['net'+k]!=None]
   if u:row.update({k+'n':len(u),k+'win':win(u,'net'+k),k+'gross':tot(u,'gross'+k),k+'net':tot(u,'net'+k),k+'mfeMedian':st.median(i['mfePct'+k]for i in u),k+'maeMedian':st.median(i['maePct'+k]for i in u)})
  details.append(row)
 for typ,f in [('全量',lambda i:True),('未收过',lambda i:i['pre']),('执行前六分钟未触及',lambda i:i['pre'] and not i['touchThroughEntry']),('执行前六分钟触及',lambda i:i['pre'] and i['touchThroughEntry']),('未触及',lambda i:i['pre'] and not i['touch']),('触及回落',lambda i:i['pre'] and i['touch']),('已收过',lambda i:not i['pre']),('越界且量速3',lambda i:not i['pre'] and i['ratio']>=3),('同批可早可等',lambda i:not i['pre'] and i['canEnter'] and i['canWait'])]:
  z=[i for i in c if f(i)]
  if not z:continue
  r=dict(group=g,kind=typ,count=len(z),passed=sum(i['canEnter']for i in z),above=sum(i['above15']for i in z),Bfills=sum(i['Bfill']for i in z),Bnet=sum(i['Bnet'] or 0 for i in z))
  for k in ('15','30','60'):
   u=[i for i in z if i['net'+k]!=None]
   if u:r.update({k+'n':len(u),k+'win':win(u,'net'+k),k+'net':tot(u,'net'+k)})
   if typ=='同批可早可等':
    w=[i for i in u if i['latenet'+k]!=None]
    r['pair'+k]=len(w);r['late'+k]=tot(w,'latenet'+k);r['early'+k]=tot(w,'net'+k)
  paths.append(r)
export('账户对照',res);export('BTC多单归因',details);export('早期候选分组',paths)
print('PASS summaries',len(res),len(details),len(paths))
