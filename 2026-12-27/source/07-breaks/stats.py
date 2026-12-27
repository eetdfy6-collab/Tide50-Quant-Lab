from pathlib import Path
from statistics import mean,median
from datetime import datetime
from collections import Counter,defaultdict
from functools import lru_cache
import csv,sys,json,io,math,random
root=Path(__file__).resolve().parent
def save(name,raw):
 f=root/'results'/name;f.parent.mkdir(exist_ok=True)
 if '--save' in sys.argv and not f.exists():f.write_bytes(raw)
 assert f.read_bytes()==raw,name
def table(name,rows):
 f=io.StringIO(newline='')
 keys=list(dict.fromkeys(k for r in rows for k in r))
 w=csv.DictWriter(f,keys);w.writeheader();w.writerows(rows)
 save(name+'.csv',f.getvalue().encode('utf-8-sig'))
def load(k):return json.loads((root/'runs'/(k+'.json')).read_bytes())
def check(a,b):assert abs(a-b)<1e-6,(a,b)
def total(a,k):return sum(v[k] for v in a)
def avg(a,k):
 b=[q[k] for q in a if k in q]
 return mean(b) if b else None
def win(a):return sum(q['net']>0 for q in a)
def sel(a,n,gs):return [r for r in a if r['n']==n and r['g'] in gs]
files=['main','july','august','sept','outside','hold','month']
packs=[load(h+f) for h in ['','loss-'] for f in files]
ac=sum([p['accounts'] for p in packs],[])
tr=sum([p['trades'] for p in packs],[])
ids={r['id']:r for r in ac}
assert len(ids)==len(ac)
grouped=defaultdict(list)
for r in tr:
 grouped[r['id']].append(r)
 q=r['q'];d=r['d'];m=2 if r['n'].endswith('2') else 1
 assert q*d>0 and r['setup']<=r['signal']<r['entry']<r['exit']<=r['end']
 check(r['entryPrice'],r['entryRaw']*(1+d*.0006*m))
 check(r['exitPrice'],r['exitRaw']*(1-d*.0006*m))
 check(r['fee'],abs(q)*(r['entryPrice']+r['exitPrice'])*.0005*m)
 check(r['net'],q*(r['exitPrice']-r['entryPrice'])-r['fee']+r['fund'])
 check(r['net'],r['gross']-r['slip']-r['fee']+r['fund'])
 check(r['margin'],abs(q)*r['entryPrice']/100)
 check(r['goal'],max(4,.8*r['margin']))
 assert r['margin']<=.05*r['eq']+1e-7
 if r['why']=='主动止盈':assert r['net']>=r['goal']-1e-7
for h in ac:
 a=grouped[h['id']];fast=[q for q in a if q['type']=='fast']
 check(100+total(a,'net'),h['eq']);check(total(fast,'net'),h['fastNet'])
 assert len(a)==h['count'] and len(fast)==h['fast'] and win(a)==h['win']
 for s in ['BTCUSDT','ETHUSDT']:
  b=sorted((q for q in a if q['s']==s),key=lambda x:x['entry'])
  assert all(x['exit']<=y['entry'] for x,y in zip(b,b[1:]))
print('PASS',len(ac),'ledgers',len(tr),'rows',sum(r['why']=='主动止盈' for r in tr),'target exits')
print('PASS',sum(p['matched'] for p in packs),'baseline ledgers',sum(p['matchedTrades'] for p in packs),'prior trades')
groups=['dev','check']
early={q['k']:q for q in load('early')}
main=[dict(r,**{k:v for k,v in early[r['k']].items() if k!='k'}) for r in sel(tr,'A',groups) if r['type']=='fast']
assert len(main)==len(early)==145
for r in main:
 assert r['d']==1 or r['s']=='ETHUSDT'
 check(r['advance'],r['d']*(r['C']-r['edge'])/r['A'])
 check(r['atrPct'],100*r['A']/r['C'])
 check(r['entryATR'],r['waitATR']+r['basisATR']+r['slipATR'])
 check(r['net']+r['delta'],r['lossNet'])
 if r['why']!='移动保护':check(r['net'],r['noTrail'])
 if r['why']=='快速突破失守':raise ValueError('unexpected exit')
A,B=[[r for r in main if r['g']==g] for g in groups]
assert [len(A),len(B)]==[67,78]
def stats(a):
 return dict(count=len(a),wins=win(a),net=total(a,'net'),average=avg(a,'net'),fixed500=total(a,'fixed'),gross=total(a,'gross'),fee=total(a,'fee'),slip=total(a,'slip'),fund=total(a,'fund'),rebate65=total(a,'net')+.65*total(a,'fee'),withoutTop=total(a,'net')-max((r['net'] for r in a),default=0),tp=sum(r['why']=='主动止盈' for r in a),protect=sum(r['why']=='移动保护' for r in a),lost=sum(r['lost']>0 for r in a),earlyCount=sum(r['live'] for r in a),earlyChange=total(a,'delta'),noTrail=total(a,'noTrail'),one=sum(bool(r['one']) for r in a),two=sum(bool(r['two']) for r in a),**{k:avg(a,k) for k in ['advance','atrPct','lag','entryATR','waitATR','waitBP','ratio','er','raw15','net15','raw60','net60','mfe60','mae60','raw240','net240']})
def match(aa,bb,strict):
 # Sorted log ATR values form a one-dimensional absolute-distance matching.
 # Uncrossing preserves the ratio bound. Max cardinality precedes distance.
 result=[]
 group=lambda x:(x['s'],x['d'],x['band'] if strict else '')
 for g in sorted(set(map(group,aa))):
  a,b=[sorted([r for r in v if group(r)==g],key=lambda r:r['atrPct']) for v in [aa,bb]]
  @lru_cache(None)
  def dp(i,j):
   if not i or not j:return (0,0,())
   picks=[dp(i-1,j),dp(i,j-1)]
   c=abs(math.log(a[i-1]['atrPct']/b[j-1]['atrPct']))
   if c<=math.log(1.25):
    k,cost,idx=dp(i-1,j-1)
    picks.append((k-1,cost+c,idx+((i-1,j-1),)))
   return min(picks)
  result.extend((a[i],b[j]) for i,j in dp(len(a),len(b))[2])
 return result
matched=[];pairs={}
for tag,strict in [('similar',False),('sameBand',True)]:
 p=match(A,B,strict);pairs[tag]=p
 print('MATCH',tag,len(p),sum(abs(math.log(u['atrPct']/v['atrPct'])) for u,v in p))
 for j,(a,b) in enumerate(p):
  assert a['s']==b['s'] and a['d']==b['d']
  if strict:assert a['band']==b['band']
  for q in (a,b):q[tag]=j+1
  matched.append(dict(method=tag,pair=j+1,s=a['s'],d=a['d'],old=a['signal'],new=b['signal'],oldATR=a['atrPct'],newATR=b['atrPct'],oldNet=a['net'],newNet=b['net'],oldFixed=a['fixed'],newFixed=b['fixed'],old60=a['raw60'],new60=b['raw60']))
assert len(pairs['similar'])==58 and len(pairs['sameBand'])==56
table('配对清单',matched)
table('145笔明细',main)
detail=[];monthly=[];randomRows=[]
for g,a in zip(groups,[A,B]):
 ids0=sorted({r['start'] for r in sel(ac,'A',[g])})
 for name,test in [('全部',lambda q:True),('前22期',lambda q:q['start'] in ids0[:22]),('低波动',lambda q:q['band']=='low'),('中波动',lambda q:q['band']=='mid'),('高波动',lambda q:q['band']=='high'),('去高波动',lambda q:q['band']!='high'),('越界不超1ATR',lambda q:q['advance']<=1),('越界超1ATR',lambda q:q['advance']>1),('回到区间',lambda q:q['lost']),('仍可早退',lambda q:q['live']),('未回区间',lambda q:not q['lost']),('可比',lambda q:q.get('similar')),('未配对',lambda q:not q.get('similar')),('严格可比',lambda q:q.get('sameBand')),('BTC多',lambda q:q['s']=='BTCUSDT'),('ETH多',lambda q:q['s']=='ETHUSDT' and q['d']>0),('ETH空',lambda q:q['d']<0)]+[(k,lambda q,k=k:q['why']==k) for k in sorted(set(q['why'] for q in a))]:
  detail.append(dict(group=g,subset=name,**stats([q for q in a if test(q)])))
 for m in sorted(set(r['entry'][:7] for r in a)):
  b=[q for q in a if q['entry'][:7]==m]
  monthly.append(dict(month=m,**stats(b)))
 # Conditional on symbol & direction, equal number of original first fills, normalize notional.
 for n in ['E','W','H']:
  kept={v['k'] for v in sel(tr,n,[g]) if v['type']=='fast'}
  b=[q for q in a if q['k'] in kept]
  buckets=defaultdict(list)
  for r in a:buckets[(r['s'],r['d'])].append(r['fixed'])
  need=Counter((r['s'],r['d']) for r in b);rng=random.Random(20261227)
  base=total(b,'fixed')
  samp=[sum(sum(rng.sample(buckets[key],v)) for key,v in need.items()) for _ in range(5000)]
  randomRows.append(dict(group=g,version=n,shared=len(b),actual=base,randomAvg=mean(samp),notWorse=sum(x>=base-1e-8 for x in samp)/len(samp)))
table('原单归因',detail);table('每月快速突破贡献',monthly);table('同笔数抽取',randomRows)
def interval(data):
 x=sorted(data)
 return dict(low=x[int(len(x)*.025)-1],high=x[int(len(x)*.975)-1])
def draw(bl,rng):
 a=rng.choices(bl,k=len(bl));return sum(y for x,y in a)/sum(x for x,y in a)
diff=[]
for tag in ['all','similar','sameBand','noHigh']:
 rng=random.Random(20261227)
 for metric in ('net','fixed','advance','entryATR','raw60'):
  blocks=[];v=[]
  for g,a in zip(groups,[A,B]):
   a=[r for r in a if tag=='all' or (tag=='noHigh' and r['band']!='high') or r.get(tag)]
   blocks.append([(len(b),total(b,metric)) for h in sel(ac,'A',[g]) for b in [[q for q in a if q['start']==h['start']]]])
   v.append(avg(a,metric))
  samp=[draw(blocks[1],rng)-draw(blocks[0],rng) for j in range(5000)]
  diff.append(dict(sample=tag,metric=metric,dev=v[0],check=v[1],diff=v[1]-v[0],**interval(samp)))
table('跨期差与重抽样',diff)
summary=[];compare=[];costs=[]
for g,a in zip(groups,[A,B]):
 for m in (0,1,6,12):
  for back in [0,.65]:
   net=0
   for r in a:
    p=r['entryRaw']*(1+r['d']*m/1e4);q=r['exitRaw']*(1-r['d']*m/1e4)
    net+=r['q']*(q-p)-abs(r['q'])*(p+q)*.0005*(1-back)+r['fund']
   costs.append(dict(group=g,slippageBP=m,feeRebate=back,net=net))
   if m==6 and back==0:check(net,total(a,'net'))
table('固定订单费用假设',costs)
for title,gs in [('主样本',groups),('2025',['dev']),('2026',['check']),('新增7月',['july']),('早期8至12月',['august','sept','outside','hold']),('近期12月',['recent']),('完整自然月',['month'])]:
 for n0 in 'ANEWTHL':
  for suffix in ('','2'):
   n=n0+suffix;a=sel(ac,n,gs)
   eq=[r['eq'] for r in a]
   summary.append(dict(segment=title,n=n,periods=len(a),count=total(a,'count'),wins=total(a,'win'),winPct=100*total(a,'win')/total(a,'count'),avgTrade=total(a,'net')/total(a,'count'),fast=total(a,'fast'),fastNet=total(a,'fastNet'),fastWins=total(a,'fastWins'),mean=mean(eq),median=median(eq),profit=sum(x>100 for x in eq),worst=min(eq),minEquity=min(z['low'] for z in a),dd=max(z['dd'] for z in a),exposure=100*total(a,'held')/total(a,'samples'),rebateMedian=median(z['reb'] for z in a),maxCount=max(z['count'] for z in a),passed=sum(z['count']>=40 and 4*z['win']>=3*z['count'] for z in a)))
   if n0!='A' and len(a)>=10:
    comp=sel(ac,'A'+suffix,gs)
    assert [r['start'] for r in a]==[r['start'] for r in comp]
    values=[v['eq']-w['eq'] for v,w in zip(a,comp)]
    rng=random.Random(20261227)
    compare.append(dict(segment=title,n=n,change=mean(values),better=sum(x>1e-6 for x in values),worse=sum(x< -1e-6 for x in values),**interval([sum(rng.choices(values,k=len(values)))/len(values) for _ in range(5000)])))
table('整户对照',summary);table('整户差异',compare)
table('各期账本',ac);table('全部交易',tr)
table('月度对照',[r for r in ac if r['g']=='month'])
context=[]
for g in groups:
 b=[r for r in packs[0]['regimes'] if r['g']==g]
 for k in ('low','mid','high'):
  context.append(dict(group=g,band=k,quarters=total(b,k),share=total(b,k)/sum(total(b,z) for z in ('low','mid','high')),candidates=sum(r['g']==g and r['band']==k for r in packs[0]['gates']),opened=sum(r['g']==g and r['band']==k for r in main)))
table('行情与信号覆盖',context);table('主样本全部直接信号',[v for v in packs[0]['gates'] if v['g'] in groups])
for g in groups:
 b=[r for r in main if r['g']==g]
 for q in b:
  row=next((z for z in sel(tr,'L',[g]) if z['k']==q['k'] and z['type']=='fast'),None)
  if row and row['entry']==q['entry'] and abs(row['q']-q['q'])<1e-8:
   check(row['net'],q['lossNet'])
print('PASS 145 direct fast trades / 58 near and 56 stricter matched pairs / 42 actionable early exits')
