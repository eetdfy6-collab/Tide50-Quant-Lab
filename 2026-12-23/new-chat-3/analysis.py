from pathlib import Path
from datetime import datetime as DT, timedelta as TD, timezone as TZ
from collections import Counter,defaultdict
from statistics import median,mean
import json,csv,html,math,os
p=Path(__file__).resolve().parent
os.chdir(p)
out=p/'outputs';out.mkdir(exist_ok=True)
zone=TZ(TD(hours=8))
date=lambda d:DT.fromisoformat('2026-'+d+':00+08:00')
def stamp(i):
 return (start+TD(minutes=i)).strftime('%m-%d %H:%M') if i is not None else ''
def ix(d):return int((date(d)-start).total_seconds()/60)
start=date('10-01 00:00')
D={s:json.loads(Path('source',s+'.json').read_text()) for s in ['BTC','ETH']}
for s,q in D.items():
 assert all(t[0]==int(start.timestamp()*1000)+i*60000 and 0<t[3]<=min(t[1],t[4])<=max(t[1],t[4])<=t[2] for i,t in enumerate(q))
 assert all(t[5]>0 for t in q[ix('10-27 00:00'):ix('11-29 00:00')])
def vsec(t):
 m,s=divmod(float(t),60)
 return f'{int(m):02}:{s:04.1f}'
adj={'A21':'A20','B10':'B09','B14':'B13'}
repeat={'B01':'A22'}
endhint={'A06':'10-30 23:51','A07':'10-30 23:51','A08':'11-01 14:26','A13':'11-03 23:44','A16':'11-04 22:45','A20':'11-05 23:53','A23':'11-08 20:29','B09':'11-11 17:31','B13':'11-12 18:18','B14':'11-12 19:56','B15':'11-12 22:01','B22':'11-14 00:09','C03':'11-17 17:53','C08':'11-19 17:13','C09':'11-19 17:13','C20':'11-23 22:20','C29':'11-24 17:02','C30':'11-25 12:07'}
def price(x):return None if x=='?' else float(x)
lev=100
MARGIN=5
BUDGET=lev*MARGIN
instruments=json.loads(Path('source/okx_public.json').read_text(encoding='utf-8-sig'))['instruments']['data']
spec={s:next(u for u in instruments if u['instId']==s+'-USDT-SWAP') for s in ['BTC','ETH']}
def sizing(s,mid,sg):
 z=spec[s];tier=json.loads(Path('source',s+'-tier.json').read_text(encoding='utf-8-sig'))['data'][0]
 step=float(z['ctVal'])*float(z['ctMult'])*float(z['lotSz'])
 entry=mid*(1+sg*.0006)
 q=math.floor(BUDGET/entry/step+1e-11)*step
 assert float(z['lever'])>=lev and int(tier['maxLever'])>=lev and float(z['minSz'])<=q/float(z['ctVal'])<=float(tier['maxSz'])
 return q,entry
TEACHER='戊辰'
allrows=[]
for pre,d in zip('ABC',('first','second','third')):
 for n,line in enumerate(Path(d,'orders.tsv').read_text(encoding='utf-8-sig').strip().splitlines(),1):
  sec,day,tm,s,side,*rest=line.split('\t')
  k=pre+str(n).zfill(2)
  lo,hi,sl,near,far=map(price,rest[:-1]);mid=(lo+hi)/2;sign=1 if side=='多' else -1;i=ix(day+' '+tm)
  assert lo<=hi and sign*(mid-sl)>0 and sign*(near-mid)>0 and (far is None or sign*(far-near)>0),k
  typ='改价 '+adj[k] if k in adj else '重申 '+repeat[k] if k in repeat else '初发'
  q=D[s];before=q[i-1][4];width=hi-lo
  where='等回落' if side=='多' and before>hi else '等反弹' if side=='空' and before<lo else '已在区间' if lo<=before<=hi else '已越界'
  risk=abs(mid-sl);a=abs(near-mid);b=abs(far-mid) if far else None
  q0,entry=sizing(s,mid,sign)
  net=lambda target:q0*(sign*(target*(1-sign*.0006)-entry)-.0005*(entry+target*(1-sign*.0006)))
  note=rest[-1].replace('；','。')
  row=dict(k=k,teacher=TEACHER,typ=typ,sec=vsec(sec),time=stamp(i),symbol=s,side=side,lo=lo,hi=hi,sl=sl,near=near,far=far,mid=mid,width=width,risk=risk,amount=q0*entry,d1=a,d2=b,r1=a/risk,r2=b/risk if b else None,n1=net(near),n2=net(far) if far else None,nsl=net(sl),before=before,where=where,end=endhint.get(k,''),note=note,i=i,sign=sign)
  allrows.append(row)
rows=[x for x in allrows if x['typ']=='初发']
marks={x['k']:x for x in allrows}
def touch(d,v):return d[3]<=v<=d[2]
def at(i,s,px,stop):
 return next((j for j in range(i,stop) if touch(D[s][j],px)),None)
def verify(x,hours=12,atmid=True):
 k=x['k'];i=x['i'];s=x['symbol'];q=D[s];mid=x['mid'];lo=x['lo'];hi=x['hi']
 begin=i+1+(1 if k=='A03' else 0);stop=min(i+hours*60+1,ix(x['end']) if x['end'] else len(q))
 ent=next((j for j in range(begin,stop) if (touch(q[j],mid) if atmid else q[j][3]<=hi and q[j][2]>=lo)),None)
 if ent is None:return '未触及',None,None,None
 ts=at(ent,s,x['sl'],stop);tp=at(ent,s,x['near'],stop)
 if ts is None and tp is None:state='仅触及入场'
 elif tp==ts or ts==ent or tp==ent:state='分钟内顺序未知'
 elif tp is not None and (ts is None or tp<ts):state='先到近目标'
 else:state='先到止损'
 return state,ent,tp,ts
for x in allrows:
 state,ent,tp,ts=verify(x);x.update(first=stamp(verify(x,atmid=False)[1]),hit=stamp(ent),tp=stamp(tp),stop=stamp(ts),state=state if x['k']!='C37' else '已编辑不判定')
 if x['k']=='C37' or x['typ'].startswith('重申'):
  x.update(first='',hit='',tp='',stop='',state='已编辑不判定' if x['k']=='C37' else '重申不判定')
def sym(s):return [x for x in rows if x['symbol']==s]
btc=sym('BTC');eth=sym('ETH');early=[x for x in btc if x['time']<'11-17'];late=[x for x in btc if x['time']>='11-17']
def count(A,key):return Counter(x[key] for x in A)
def series(A,key):return [x[key] for x in A if x[key] is not None]
def med(A,key):return median(series(A,key))
def stat(A):
 return [len(A),count(A,'side'),count(A,'width'),count(A,'where'),[(k,med(A,k)) for k in ['risk','d1','d2','r1','r2','n1','n2','nsl']],sum(v>=4 for v in series(A,'n2'))]
def outs():
 for A in [rows,btc,eth,early,late]:print(stat(A))
 for h in [6,12,24]:print(h,Counter(verify(x,h)[0] for x in rows if x['k']!='C37'))
 for k in ['width','risk','d1','d2']:
  val=med(early,k);vals=series(late,k);print(k,val,len(vals),sum(v==val for v in vals),sum(abs(v-val)<=100 for v in vals))
 print('R1',count(btc,'risk'),count(btc,'d1'),count(btc,'d2'))
 for x in rows:
  if x['k'] in ('A01','A02','A05','B27','B28','C01','C03','C12','C22','C30','C33','C34','C16','C36'):print(x['k'],x['time'],x['before'],x['where'],x['first'],x['hit'],x['tp'],x['stop'],x['state'])
 print(len(allrows),len(rows),len(set(x['time'] for x in rows)))
if __name__=='__main__':outs()
