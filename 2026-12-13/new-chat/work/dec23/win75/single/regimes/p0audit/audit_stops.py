"""只读本地 FXG 回放与行情。结果仅写入脚本自身目录。"""
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
from pathlib import Path
from datetime import datetime, timezone, timedelta
from statistics import median
from collections import Counter
import csv, json, sys
here=Path(__file__).resolve().parent
base=here.parent
study=Path(sys.argv[1])
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
history=read(base/'follow-history.json')
recent=read(base/'follow-recent.json')
boundary=history['hi']
assert boundary==recent['lo']
last=recent['hi']-60000
M=60000; H=60*M; Q=15*M
F=.0005; SL=.0006
zone=timezone(timedelta(hours=8))
fmt=lambda t:datetime.fromtimestamp(t/1000,zone).strftime('%Y-%m-%d %H:%M') if t else ''
tf=lambda a:'是' if a else '否'
def step(x,tick,up):
 z=Decimal(str(tick))
 return float((Decimal(str(x))/z).to_integral_value(rounding=ROUND_CEILING if up else ROUND_FLOOR)*z)
def rows(s):
 sym=s[:-4]
 m={v[0]:v for v in read(study/'bulk'/(s+'-m.json'))}
 m.update({v[0]:v for v in read(base/'data'/(sym+'-m.json'))})
 f={int(v['fundingTime']):float(v['realizedRate']) for v in read(study/'data'/(sym+'-f-0.json')) if int(v['fundingTime'])<boundary}
 f.update({int(t):float(r) for t,r in read(base/'data'/(sym+'-f.json')) if int(t)>=boundary})
 tick=float(read(study/'data'/(sym+'-r-0.json'))[0]['tickSz'])
 assert all(t in f for t in range(history['lo'],recent['hi'],8*H))
 assert all(m.get(t,[None])[0]==t and m[t][-1]==1 for t in range(history['lo']-8*H,recent['hi'],M))
 return m,f,tick
def calc(z,group,ordinal,seq,periodEnd):
 s=z['s']; d=1 if z['side']=='long' else -1
 if s not in cache: cache[s]=rows(s)
 m,f,tick=cache[s]
 a=z['start'];b=z['end'];entry=z['entry'];q=d*150/entry
 assert a%Q==0 and b>a and b%M==0 and b<=a+12*H
 assert abs(m[a][1]*(1+d*SL)-entry)<1e-8
 # 只用入场前已结束的 15m K 线复算原有 ATR14
 prior=[]
 for t in range(a-14*Q,a,Q):
  hi=max(m[t+i*M][2] for i in range(15))
  lo=min(m[t+i*M][3] for i in range(15))
  c=m[t-M][4]
  prior.append(max(hi,c)-min(lo,c))
 atr=sum(prior)/14
 dist=max(.008,min(.02,2*atr/m[a-M][4]))
 stop=step(entry*(1-d*dist),tick,d>0)
 target=step(entry*(1+2*d*dist),tick,d<0)
 rates={t:-q*r*m[t-M][4] for t,r in f.items() if a<t<=min(last,max(a+12*H,b+H))}
 def obs(t):
  mark=m[t][1];cash=sum(v for u,v in rates.items() if u<=t)
  fill=mark*(1-d*SL)
  fee=.075+abs(q)*fill*F
  net=q*(fill-entry)-fee+cash
  return dict(t=t,mark=mark,fill=fill,fee=fee,fund=cash,net=net,move=d*(mark/entry-1),hit=(mark-target)*d>=0 and net>=4)
 out=obs(b)
 assert all(abs(out[k]-z['exit' if k=='fill' else k])<1e-7 for k in ['fill','fee','fund','net'])
 first=next(t for t in range(a+M,b+M,M) if (m[t][1]-stop)*d<=0)
 assert first==b
 pre=[obs(t) for t in range(a+M,b,M)]
 assert not any(r['hit'] for r in pre)
 assert not any(r['move']>=dist for r in pre if d>0)
 assert not any((m[r['t']-M][4]/entry-1)*d>=dist for r in pre+[out] if d<0 and r['t']%Q==0)
 best=max(pre,key=lambda r:r['move'],default=None)
 mfe=max(0,best['move']) if best else 0
 seg='多' if d>0 else '空'
 rid=('H' if group=='历史' else 'R')+str(ordinal).zfill(2)
 rec={'编号':rid,'窗口':group,'全段平仓序号':seq,'合约':s,'方向':seg,'开仓北京时间':fmt(a),'止损北京时间':fmt(b),'持仓分钟':(b-a)//M,'原12小时到期':fmt(a+12*H),
 '含滑点开仓价':entry,'15分钟ATR14':atr,'初始风险距离%':100*dist,'原止损触发线':stop,'上分钟标记价':m[b-M][1],'止损分钟标记价':out['mark'],'含滑点止损成交价':out['fill'],'重算首触止损时刻':fmt(first),'时间与成交核实':'一致','原2R目标触发线':target,'原双边手续费U':out['fee'],'原资金费净收支U':out['fund'],'止损净额U':out['net'],
 '止损前可用分钟数':len(pre),'最大有利变动%':100*mfe if pre else None,'最大有利变动R':mfe/dist if pre else None,'最大有利变动时间':fmt(best['t']) if mfe>0 else '','最大有利时标记价':best['mark'] if mfe>0 else None,'止损前最高可平净额U':max((r['net'] for r in pre),default=None),'历史与近期交界跨段':tf(group=='历史' and max(a+12*H,b+H)>=boundary),'分钟内先后顺序':'不可知'}
 after=[obs(t) for t in range(b+M,min(last,max(a+12*H,b+H))+M,M)]
 details=[]
 for tag,limit in [('止损后1小时',b+H),('至原到期',a+12*H)]:
  rws=[r for r in after if r['t']<=limit]
  firsthit=next((r for r in rws if r['hit']),None)
  possible=next((r for r in rws if (r['mark']-target)*d>=0),None)
  surplus=next((r for r in rws if r['net']>=4),None)
  bounded=limit>=periodEnd
  strict=firsthit and firsthit['t']<periodEnd
  status='是' if firsthit else ('右截断待定' if limit>last else '否' if limit>b else '到期无窗口')
  original='是' if strict else ('右截断待定' if bounded else '否' if limit>b else '到期无窗口')
  vals={'观察至':fmt(min(limit,last)),'计划分钟数':(limit-b)//M,'实测分钟数':len(rws),'原分段右截断':tf(bounded),'原分段双达标':original,'跨段后右截断':tf(limit>last),'可用样本触2R':tf(possible),'可用样本净达4U':tf(surplus),'双达标':status,'首次双达标时间':fmt(firsthit['t']) if firsthit else '','首次双达标标记价':firsthit['mark'] if firsthit else None,'首次双达标净额U':firsthit['net'] if firsthit else None,'首次双达标资金费U':firsthit['fund'] if firsthit else None,'最高假设净额U':max((r['net'] for r in rws),default=None),'最差假设净额U':min((r['net'] for r in rws),default=None)}
  if limit==a+12*H:
   loss=min([out['net']]+[u['net'] for u in rws if not firsthit or u['t']<=firsthit['t']])
   vals['窗口内首次达标前含止损最低假设净额U']=loss
  rec.update({tag+k:v for k,v in vals.items()})
 rec['观察期内缺失分钟数']=0
 return rec
cache={}; buckets={}
for tag,obj,count in [('历史',history,46),('近期',recent,6)]:
 target,=[a for a in obj['results'] if (a['id'],a['capital'],a['cost'],a['delay'])==('FXG',100,1,0)]
 zset=[]
 for seq,t in enumerate(target['trades'],1):
  if t['why']=='止损':zset.append(calc(t,tag,len(zset)+1,seq,obj['hi']))
 assert len(zset)==count
 buckets[tag]=zset
buckets['合计']=buckets['历史']+buckets['近期']
for tag,arr in buckets.items():
 with (here/('普通止损归因-'+tag+'.csv')).open('w',encoding='utf-8-sig',newline='') as fp:
  w=csv.DictWriter(fp,fieldnames=list(arr[0]))
  w.writeheader()
  for r in arr:w.writerow({k:round(v,10) if isinstance(v,float) else v for k,v in r.items()})
 print(tag,len(arr),Counter(r['方向'] for r in arr),'净额',sum(r['止损净额U'] for r in arr))
 print('MFE样本与中位数',sum(r['止损前可用分钟数']>0 for r in arr),median(r['最大有利变动R'] for r in arr if r['止损前可用分钟数']),'有正净',sum((r['止损前最高可平净额U'] or 0)>0 for r in arr),'半R',sum((r['最大有利变动R'] or 0)>=.5 for r in arr))
 for win in ['止损后1小时','至原到期']:
  print(win,Counter(r[win+'双达标'] for r in arr),Counter(r[win+'原分段双达标'] for r in arr),Counter(r[win+'可用样本触2R'] for r in arr),'id',[r['编号'] for r in arr if r[win+'双达标']=='是'])
  print('最差',min(r[win+'最差假设净额U'] for r in arr if r[win+'最差假设净额U'] is not None))

