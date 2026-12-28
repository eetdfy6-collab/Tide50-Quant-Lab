from pathlib import Path
import math,datetime as dt,json,csv,statistics as st
p=Path(__file__).resolve().parent;M=60000;F=.0005;SL=.0006;tz=dt.timezone(dt.timedelta(hours=8))
def bj(t):return dt.datetime.fromtimestamp(t/1000,tz).strftime('%Y-%m-%d %H:%M:%S')
def save(name,rows):
 with (p/(name+'.csv')).open('w',newline='',encoding='utf-8-sig')as f:
  w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
def data(n):return json.loads((p/(n+'.json')).read_bytes())
def get(j,key):
 rows=data('seconds/'+j['name']+'_'+key+'0')
 assert all(b[0]-a[0]==1000 for a,b in zip(rows,rows[1:]))
 return {z[0]:z for z in rows}
def net(q,a,b,h):return (b-a)*q-abs(q)*(a+b)*F+h
def ret(j,pnl):return 500*pnl/abs(j['qty']*j['price'])
def snap(v,tick,up):return round((math.ceil if up else math.floor)(v/tick)*tick,8)
def replay(j,path,t0,raw,ins):
 # Freeze accepted trade and size. Ignore pre-admission seconds on the first bar.
 d=j['dir'];q=j['qty'];u=j['u'];tick=path['tick'];dist=path['dist'];entry=raw*(1+d*SL)
 level=stop=snap(entry*(1-d*dist),tick,d>0);take=snap(entry*(1+2*d*dist),tick,d<0)
 protect=False;fund=0;rows=path['marks'];worst=0
 for index,row in enumerate(rows[1:],1):
  t,px,_,_,_,trade,bar,close,trend,rate=row
  prev=rows[index-1]
  if t<=t0:continue
  fund+=-q*rate*prev[4]
  extreme=prev[3 if d>0 else 2]
  if index==1 and t0>u:
   ext=[v[3 if d>0 else 2]for k,v in ins.items()if t0<=k<t]
   assert len(ext)==(t-t0)//1000
   extreme=(min if d>0 else max)(ext)
  worst=min(worst,q*(extreme-entry)-abs(q)*entry*F+fund)
  pierced=d*(extreme-stop)<=0
  trigger=px if d>0 else close if bar>t0 else None
  if not pierced and not protect and trigger!=None and d*(trigger/entry-1)>=dist:
   stop=snap(entry*(1+d*.0025),tick,d>0);protect=True
  val=net(q,entry,trade*(1-d*SL),fund)
  if pierced or d*(px-stop)<=0:why='移动保护'if protect else '止损'
  elif d*(px-take)>=0 and val>=path['goal']:why='主动止盈'
  elif bar>t0 and d*trend<0:why='小时区间反向'
  elif t-t0>=720*M:why='持仓超时'
  else:continue
  return dict(entry=entry,stop=level,take=take,exit=bj(t),why=why,net=val,delta500=ret(j,val-j['net']),flip=int((val>0)!=(j['net']>0)),mae500=ret(j,worst))
 raise ValueError(j)
def run():
 jobs=data('jobs');paths=data('paths')
 scen=[];hits=[];offsets=[];audit=[];cols=[0,1,5,10,15,30,45,60]
 for j in jobs:
  name=j['name'];d=j['dir'];q=j['qty'];u=j['u'];v=j['v'];cloud=name.startswith('case')
  entry=get(j,'int');mark=get(j,'inm');out=get(j,'outm');trade=get(j,'outt')
  h=j if cloud else paths[name]
  assert abs(net(q,j['price'],h['exitPrice'],h['fund'])-j['net'])<1e-7
  if cloud:
   full=sorted([r for f in (p/'seconds').glob(name+'_holdm*.json')for r in json.loads(f.read_bytes())])
   assert [r[0]for r in full]==list(range(u,v+M,1000))
  for offset in cols:
   tm=u+1000*offset;raw=entry[tm][1];assert entry[tm][5]>0
   if cloud:
    fill=raw*(1+d*SL);stop=snap(fill*(1-d*.008),.1 if j['s']=='BTC' else .01,d>0)
    hit=next((r[0] for r in full if tm<=r[0]<=j['exit']-1000 and d*(r[3 if d>0 else 2]-stop)<=0),None)
    offsets.append(dict(name=name,seconds=offset,entry=fill,stop=stop,hit=bj(hit) if hit else '观察内未触及'))
   else:
    z=replay(j,h,tm,raw,mark)
    if offset==0:
     assert abs(z['net']-j['net'])<1e-7 and z['why']==j['why']and z['exit']==bj(j['v']) and abs(z['stop']-j['stop'])<1e-7,(name,z,j)
    scen.append(dict(name=name,s=j['s'],minutes=bj(u),seconds=offset,**z))
  if j['why']!='止损':continue
  breach=next(r[0]for r in out.values()if d*(r[3 if d>0 else 2]-j['stop'])<=0)
  assert v-M<=breach<v
  if cloud:assert breach==next(r[0]for r in full if r[0]>=j['entry']and d*(r[3 if d>0 else 2]-j['stop'])<=0)
  for lag in [1,2,5,10,15,30,60]:
   a=breach+lag*1000
   while not trade[a][5]:a+=1000
   raw=trade[a][1];fill=raw*(1-d*SL);val=net(q,j['price'],fill,h['fund'])
   hits.append(dict(name=name,source='cloud' if cloud else 'LG',s=j['s'],stop=j['stop'],trigger=bj(breach),elapsed=round((j.get('exit',v)-breach)/1000,3),lag=lag,used=(a-breach)//1000,raw=raw,price=fill,oldRaw=j['exitRaw'],oldNet=j['net'],newNet=val,change=val-j['net'],change500=ret(j,val-j['net']),gapCost=q*(j['stop']-raw),exitSlip=q*(raw-fill),fees=F*abs(q)*(j['price']+fill),fund=h['fund']))
   assert abs(q*(j['stop']-j['price'])-hits[-1]['gapCost']-hits[-1]['exitSlip']-hits[-1]['fees']+h['fund']-val)<1e-7
 assert len(hits)==56 and len(scen)==168
 save('stop',hits);save('lag',scen);save('cloud',offsets)
 return hits,scen,offsets
if __name__=='__main__':
 hits,scen,offsets=run()
 for val,key in [(hits,'lag'),(scen,'seconds')]:
  for k in sorted(set(a[key]for a in val)):
   z=[x for x in val if x[key]==k];q=[x.get('delta500',x.get('change500'))for x in z if x['name'].startswith('lg')]
   print(key,k,'normalized',len(q),round(sum(q),3),round(min(q),3),round(max(q),3),'better',sum(x>1e-7 for x in q),'flip',sum(x.get('flip',0)for x in z),'cloud', [round(x['newNet'],3)for x in z if x['name'].startswith('case')])
 print([(k['seconds'],k['hit'])for k in offsets[:8]])
