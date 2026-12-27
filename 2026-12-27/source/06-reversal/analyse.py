"""Offline audit, exports and paired comparisons. Requires Python 3.11+."""
from pathlib import Path
from statistics import mean,median
from collections import Counter,defaultdict
from datetime import datetime,timedelta
import csv,json,random,sys,math,io
home=Path(__file__).resolve().parent
def load(s):return json.loads((home/'out'/(s+'.json')).read_bytes())
def total(a,k):return sum(x[k] for x in a)
def near(a,b):assert abs(a-b)<1e-7,(a,b)
def mins(a,b):return (datetime.fromisoformat(a)-datetime.fromisoformat(b)).total_seconds()/60
def rowsort(a):return sorted(a,key=lambda z:(z['start'],z['n']))
def dump(s,data):
 path=home/'results'/s
 if '--save' in sys.argv and not path.exists():
  path.parent.mkdir(exist_ok=True);path.write_bytes(data)
 assert path.read_bytes()==data,path
def table(s,rows):
 fields=list(dict.fromkeys(k for r in rows for k in r))
 f=io.StringIO(newline='');w=csv.DictWriter(f,fields)
 w.writeheader();w.writerows(rows)
 dump(s+'.csv',f.getvalue().encode('utf-8-sig'))
def netwin(a):return sum(r['net']>0 for r in a)
def rate(a,b):return 100*a/b if b else None
def group(a,gs,n):return [r for r in a if r['g'] in gs and r['n']==n]
def stats(a):
 b=total(a,'count');r=total(a,'retest')
 return dict(periods=len(a),count=b,wins=total(a,'win'),winpct=rate(total(a,'win'),b),avgNet=total(a,'net')/b,mean=mean(z['eq'] for z in a),median=median(z['eq'] for z in a),positive=sum(z['eq']>100 for z in a),lowestEnd=min(z['eq'] for z in a),lowestEquity=min(z['low'] for z in a),maxDD=max(z['dd'] for z in a),timepct=rate(total(a,'held'),total(a,'samples')),maxCount=max(z['count'] for z in a),reach40=sum(z['count']>=40 for z in a),reach75=sum(4*z['win']>=3*z['count']>0 for z in a),both=sum(4*z['win']>=3*z['count']>=120 for z in a),tp=total(a,'tp'),medianRebate=median(z['reb'] for z in a),positiveRebate=sum(z['reb']>100 for z in a),fees=total(a,'fee'),slip=total(a,'slip'),fund=total(a,'fund'),ret=r,rwin=total(a,'rwin'),rnet=total(a,'rnet'),rmean=total(a,'rnet')/r if r else None,retpct=rate(total(a,'rwin'),r))
files=['main','outside','hold','sept','august','month']
z=[load(b+k) for b in ['','reverse-'] for k in files]
ac,orders,att=[sum((p[v] for p in z),[]) for v in ('accounts','trades','attempts')]
aids={a['id']:a for a in ac}
assert len(ac)==len(aids)==1142
tr=defaultdict(list);placed={(r['id'],r['k']):r for r in att}
assert len(placed)==len(att)
for r in orders:
 id=r['id'];tr[id].append(r)
 stress=2 if r['n'].endswith('2') else 1
 fee=.0005*stress;sl=.0006*stress
 entryfee=.0002*stress if r['passive'] and r['n'][0]!='C' else fee
 assert r['margin']<=.05*r['eq']+1e-7 and mins(r['entry'],r['signal'])>=1
 near(r['entryPrice'],r['entryRaw']*(1+(0 if r['passive'] else r['d']*sl)))
 near(r['exitPrice'],r['exitRaw']*(1-r['d']*sl))
 near(r['margin'],abs(r['q'])*r['entryPrice']/100)
 near(r['goal'],max(4,r['margin']*.8))
 near(r['fee'],abs(r['q'])*(r['entryPrice']*entryfee+r['exitPrice']*fee))
 near(r['gross'],r['q']*(r['exitRaw']-r['entryRaw']))
 near(r['net'],r['q']*(r['exitPrice']-r['entryPrice'])-r['fee']+r['fund'])
 near(r['net'],r['gross']-r['fee']-r['slip']+r['fund'])
 if r['why']=='主动止盈':assert r['net']>=r['goal']-1e-7
 if r['passive']:
  p=placed[(id,r['k'])]
  assert p['status']=='filled' and p['fillMinute']==r['entry'] and p['limit']==r['entryPrice']
  assert p['arrive']<=p['fillMinute']<p['expiry'] and p['vol']>=p['contracts']-1e-9
  assert p['d']*(p['limit']-p['extreme'])>=p['hurdle']-1e-9
for a in ac:
 b=tr[a['id']]
 assert len(b)==a['count'] and netwin(b)==a['win']
 near(100+total(b,'net'),a['eq'])
 for k in ('fee','slip','fund'):near(a[k],total(b,k))
 for s in ('BTCUSDT','ETHUSDT'):
  d=sorted((r for r in b if r['s']==s),key=lambda r:r['entry'])
  assert all(r['exit']<=q['entry'] for r,q in zip(d,d[1:]))
for r in att:
 assert mins(r['expiry'],r['signal'])==15 and mins(r['arrive'],r['decision'])==(r['n'][0]=='D')
 if r['status']=='crossed':assert r['d']*(r['atOpen']-r['limit'])<=0
 if r['status']=='expired':assert r['seen']==mins(r['expiry'],r['arrive'])
assert sum(r['passive'] for r in orders)==sum(r['status']=='filled' for r in att)
table('账户逐期',rowsort(ac));table('原始成交',orders);table('委托与撤单',att)
table('反手信号',sum((v['gates'] for v in z[6:]),[]));table('确认信号',sum((v['gates'] for v in z[:6]),[]))
gs0=['dev','check']
parts={'主样本':gs0,'2025':['dev'],'2026前11月':['check'],'2024年8月':['august'],'2024年9至12月':['sept','outside','hold'],'2026年12月前15天':['recent'],'自然月':['month']}
summary=[];pairs=[];attrib=[]
for title,gs in parts.items():
 for n in ['A','R','Y','P','S','D','C','F']:
  for flag in ('','2'):
   name=n+flag;a=group(ac,gs,name)
   if not a:continue
   summary.append(dict(group=title,n=name,**stats(a)))
   if n in 'PF' and len(a)>=6:
    for base in ('A','R','Y'):
     b={r['start']:r for r in group(ac,gs,base+flag)}
     delta=[r['eq']-b[r['start']]['eq'] for r in a]
     rng=random.Random(20261227)
     sample=sorted(sum(rng.choices(delta,k=len(delta)))/len(delta) for _ in range(5000))
     pairs.append(dict(group=title,n=name,base=base+flag,N=len(a),mean=mean(delta),low=sample[124],high=sample[4874],better=sum(x>1e-7 for x in delta),worse=sum(x< -1e-7 for x in delta)))
   if title in ['主样本','2025','2026前11月','自然月']:
    trades=group(orders,gs,name)
    for typ in ['breakout','fast','both_breaks','pullback','retest','wait','reverse']:
     rows=[r for r in trades if r['type']==typ or typ=='both_breaks' and r['type'] in ['breakout','fast']]
     if not rows:continue
     fee=total(rows,'fee');slip=total(rows,'slip');net=total(rows,'net');gross=total(rows,'gross');fund=total(rows,'fund')
     attrib.append(dict(group=title,n=name,kind=typ,count=len(rows),win=netwin(rows),gross=gross,fee=fee,slip=slip,fund=fund,net=net,reb65=net+.65*fee,fixed500=total(rows,'fixed'),excludeBest=net-max(r['net'] for r in rows)))
table('策略汇总',summary);table('配对差额',pairs);table('亏损来源',attrib)
m=[dict(月份=a['start'][:7],版本=a['n'],开仓=a['count'],净赢=a['win'],净胜率百分比=rate(a['win'],a['count']),月末余额=a['eq'],期内最低=a['low'],最大回撤百分比=a['dd'],手续费=a['fee'],滑点=a['slip'],资金费收付=a['fund'],主动止盈=a['tp'],月末假定返费65后=a['reb'],同时达标='是' if a['count']>=40 and 4*a['win']>=3*a['count'] else '否') for a in rowsort(ac) if a['g']=='month']
table('按自然月核查',m)
yp=[]
for g in ('dev','check','recent','august','sept','outside','hold','month'):
 base=[r for r in z[5 if g=='month' else 4 if g=='august' else 3 if g=='sept' else 2 if g=='hold' else 1 if g=='outside' else 0]['gates'] if r['g']==g]
 y={r['k']:r for r in group(orders,[g],'Y') if r['type']=='retest'}
 p={r['k']:r for r in group(orders,[g],'P') if r['type']=='retest'}
 attempts={r['k']:r for r in group(att,[g],'P')}
 for a in base:
  k=a['k'];u=y.get(k,{});v=p.get(k,{});b=attempts.get(k,{})
  label={'expired':'过期','crossed':'到达时已越价','filled':'模拟成交','size':'额度不足','skip':'未获执行机会'}[b.get('status','skip')]
  yp.append(dict(批次=g,回踩=a['retest'],合约=a['s'][:3],方向='多' if a['d']==1 else '空',确认=a['confirm'],挂价=b.get('limit'),挂单结果=label,成交分钟=b.get('fillMinute'),市价版开仓=u.get('entryPrice'),市价版净额=u.get('net'),挂单版净额=v.get('net'),挂单版退出=v.get('why'),市价版退出=u.get('why'),同信号改善基点=(u['entryPrice']-v['entryPrice'])*a['d']*10000/u['entryPrice'] if u and v else None))
table('确认后的每次机会',yp)
evt=load('events')
table('失守后一小时观察',evt)
assert len(evt)==67 and len([a for a in evt if not a.get('excluded')])==65
assert len([a for a in yp if a['批次'] in gs0 and a['挂单版净额']!=None])==19
print('PASS',len(ac),'accounts',len(orders),'trades',len(att),'requests',sum(r['why']=='主动止盈' for r in orders),'target exits')
print('MATCHED',sum(p['matched'] for p in z),'prior ledgers',sum(p['matchedTrades'] for p in z),'prior trades')
if '--show' in sys.argv:
 for a in summary:
  if a['group'] in ('主样本','自然月') and a['n'] in ('A','R','Y','P','F','P2'):print({k:round(i,4) if isinstance(i,float) else i for k,i in a.items()})
 for p in pairs:
  if p['group'] in ('主样本','2026前11月') and p['n'] in ('P','P2'):print(p)
 print('Avg saved bp',mean(q['同信号改善基点'] for q in yp if q['批次'] in gs0 and q['同信号改善基点']!=None))
