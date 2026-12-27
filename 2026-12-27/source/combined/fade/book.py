from common import *
from fetch import dates,ts,digest,source
from decimal import Decimal
import gzip
daylist=dates();book={};dayR=[];checks=[];identified=[];count=0
refs={(i['信号'],ts(i['分钟'])):i for i in load('分钟对账')}
rows=[r for r in load('原单对照') if r['g'] in years+['recent'] and r['n']=='U']
index={ts(i['signal']):i for i in rows}
def audit(k,n,h):
 raw=gzip.decompress((root/(str(k)+'.gz')).read_bytes());assert digest(raw)==h
 x=index[k];time=x['signal']
 ids=set();last=0;by=defaultdict(list);qty=Counter()
 for line in raw.splitlines():
  s,i,d,p,q,t=line.split(b',')[:6];j=int(t)
  assert s==b'ETH-USDT-SWAP' and i not in ids and d in (b'buy',b'sell') and k<=j<k+300000 and last<=j
  ids.add(i);last=j
  q=Decimal(q.decode());assert q>0 and float(p)>0
  by[j-j%60000].append((float(p),q));qty[d]+=q
 assert len(ids)==n
 buy=qty[b'buy'];sell=qty[b'sell']
 result=dict(笔数=n,买量=buy,卖量=sell,卖占比=float(sell/(sell+buy)),净买量=buy-sell)
 if x['可判']=='0':return dict(result,校验='已退出')
 valid=True
 for j in range(k,k+300000,60000):
  y=refs[time,j]
  if not by[j]:valid=False;continue
  prices,sizes=zip(*by[j]);total=sum(sizes)
  delta=float(total)-float(y['量'])
  diff=max(abs(float(y[k0])-v)for k0,v in zip('开高低收',[prices[0],max(prices),min(prices),prices[-1]]))
  checks.append(dict(信号=time,分钟=y['分钟'],笔数=len(prices),成交量=total,量差=delta,价格最大偏差=diff))
  if abs(delta)>1e-6 or diff>1e-7:valid=False
 if not valid:return dict(result,校验='分钟冲突')
 stalled=min(float(x[a])for a in ('last','now'))>=float(x['c'])
 more=sell>buy;loss=float(x['六分净额'])<=0
 return dict(result,校验='通过',卖多=int(more),未跌=int(stalled),卖多未跌=int(more and stalled),可退=int(loss),退出=int(loss and more and stalled),四组=('卖多' if more else '买多或平')+('未跌' if stalled else '其他'))
for day,keys in sorted(daylist.items()):
 root=folder/('ticks' if (folder/'ticks'/(day+'.json')).exists() else 'partial')
 f=root/(day+'.json')
 if not f.exists():continue
 d=json.loads(f.read_bytes());start=ts(day+' 00:00')
 assert d['date']==day and d['url']==source(day) and len(d['hash'])==64
 assert abs(d['first']-start)<60000
 if root.name=='partial':assert d['first']<min(keys) and d['last']>=max(keys)+300000
 else:assert abs(d['last']-start-86400000)<60000
 d['来源范围']='流式前缀' if root.name=='partial' else '完整日包'
 assert set(map(int,d['segments']))==set(keys)
 dayR.append({k:v for k,v in d.items() if k!='segments'})
 for stamp,(n,h) in d['segments'].items():
  k=int(stamp);assert k not in book;book[k]=audit(k,n,h);count+=n
for i in rows:
 x=book.get(ts(i['signal']),dict(校验='缺档'))
 identified.append({k:i[k] for k in ['g','signal','entry','exit','why','net','fixed','可判','c','last','now','六分净额','同仓差','折算差','后续上涨','后续空净额','A']}|x)
print('PASS tape daily',len(dayR),'segments',len(book),'ticks',count,'minutes',len(checks),dict(Counter(i['校验']for i in identified)),flush=True)
for v in checks:
 if abs(v['量差'])>1e-6 or v['价格最大偏差']>1e-7:print('Mismatch',v)
if '--dry' in sys.argv:raise SystemExit()
ok=[i for i in identified if i['校验']=='通过']
old=periods(ok,'四段');summaryR=[];groups=[]
for flag in ['卖多未跌','未跌','卖多','退出']:
 for j,g in enumerate(years+['四段','recent']):
  x=periods(ok,g)
  y=[r for r in x if int(r[flag])]
  z=[r for r in x if not int(r[flag])]
  row=dict(规则=flag,段=g,笔数=len(x),命中=len(y),其中亏=len(y)-wins(y),反弹=int(tot(y,'后续上涨')),空均=avg(y,'后续空净额'),其余=len(z),其余反弹=int(tot(z,'后续上涨')),其余空均=avg(z,'后续空净额'))
  if flag=='退出':
   row.update(同仓差=tot(y,'同仓差'),折算差=tot(y,'折算差'),少亏=wins(y,'同仓差'))
   row.update(bootstrap(y,'折算差',937+j))
  summaryR.append(row)
  if g=='四段' or flag=='卖多未跌':print(row)
for g in years+['四段']:
 for k,b in group(periods(ok,g),lambda i:i['四组']).items():
  y=[r for r in b if r['可退']]
  groups.append(dict(段=g,组=k,笔数=len(b),其中盈利=wins(b),后续反弹=int(tot(b,'后续上涨')),后续空均=avg(b,'后续空净额'),原等额均=avg(b,'fixed'),可退=len(y),同仓变化=tot(y,'同仓差')))
print([r for r in groups if r['段']=='四段'])
for k,b in [('分笔来源',dayR),('量价对账',checks),('订单流明细',identified),('订单流汇总',summaryR),('量价四组',groups)]:export(k,b)
