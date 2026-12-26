from init import *
import csv,collections as c,json,io,statistics as st
from datetime import datetime as dt
def read(p):
 with Path(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def write(n,head,rows):
 b=io.StringIO(newline='');w=csv.writer(b);w.writerow(head.split())
 for r in rows:
  assert len(r)==len(head.split())
  w.writerow(r)
 store('results/'+n+'.csv',b.getvalue().encode('utf-8-sig'))
def eq(x,y,tol=5e-6):assert abs(float(x)-float(y))<tol,(x,y)
def f(x,k='net'):return float(x[k])
def agg(a,k='net'):return sum(f(x,k) for x in a)
def rounded(z):return round(float(z),4) if z!='' else ''
def getrow(r,ks):return [rounded(r[k]) for k in ks.split()]
models=['A','T','S','AT','AS','W','AW','X','Y']
names=dict(zip(models,['原版','触边','刺破收回','原版加触边','原版加刺破','影线外止损','原版加影线外止损','小止盈触边诊断','小止盈刺破诊断']))
S={};trades={};ws={};night={};matched=0
for base in ['out','out2']:
 for p in sorted(Path(base).glob('*-stats.csv')):
  data=str(p)[:-10]
  b=c.defaultdict(list)
  for q in read(data+'-orders.csv'):b[q['key']].append(q)
  daily=json.loads(Path(data+'-daily.json').read_text('utf8'))
  for z in read(p):
   k=z['key'];t=b[k];assert z['lev']=='100' and not z['breach'],k
   assert len(t)==int(z['n']) and sum(f(x)>0 for x in t)==int(z['w'])
   if k in S:
    assert S[k]==z and len(trades[k])==len(t)
    for q,a in zip(trades[k],t):assert all(q[j]==a[j] for j in q)
    matched+=1
   eq(agg(t),z['net']);eq(f(z)+100,z['end']);eq(sum(daily[k].values()),z['net'])
   eq(agg(t,'fee'),f(z,'cost'));eq(agg(t,'slip'),f(z,'slippage'));eq(agg(t,'funding'),f(z,'funding'));eq(agg(t,'gross'),f(z,'gross'))
   eq(f(z,'end')+.65*f(z,'cost'),z['reb65'])
   active={}
   for o in sorted(t,key=lambda x:int(x['entryMs'])):
    active={s:v for s,v in active.items() if v>int(o['entryMs'])}
    assert o['asset'] not in active and len(active)<2
    active[o['asset']]=int(o['exitMs'])
    assert o['signal']<o['entryTime']<=o['exitTime']
    eq(f(o,'margin')*100,o['N']);assert f(o,'margin')<=.05*f(o,'before')+1e-7
    eq(f(o,'gross')-f(o,'fee')-f(o,'slip')+f(o,'funding'),f(o))
    eq(f(o,'q')*(f(o,'exit')-f(o,'entry'))-f(o,'fee')+f(o,'funding'),f(o))
    if z['id'] not in ['X','Y']:eq(max(4,f(o,'margin')*.8),o['goal'])
    if o['why']=='TP':assert f(o)+1e-8>=f(o,'goal')
    if o['kind']=='range':
     assert f(o,'estimated')>=f(o,'goal')-1e-7 and f(o,'er')<.300000001
     if z['id'] in ['W','AW']:
      assert (f(o,'extreme')-f(o,'stop'))*f(o,'side')>0
   S[k]=z;trades[k]=t
  for r in read(data+'-15d.csv'):
   k=(r['group'],r['id'],r['start'])
   assert r['lev']=='100' and not r['breach'] and (k not in ws or r==ws[k]);ws[k]=r
rows=[];months=[];exits=[];events=[];win=[];first=[];summary=[];annotations=[]
for k,z in sorted(S.items()):
 m=z['id'];a=trades[k];label=z['from'][:10]+' 到 '+z['to'];meta=[label,m,names[m]]
 rows.append(meta+getrow(z,'fee slip delay n w wr net end avg dd low gross cost slippage funding reb60 reb65 exposure tp minTp nRange wRange netRange repeat flip flipNet setupN busy price stop room goal friction opened denied')+[k])
 if not k.endswith('_5_6_1'):continue
 if z['period']=='full':
  first.append([m,names[m]]+getrow(z,'n w wr net end dd gross cost slippage funding reb65 flip flipNet')+[rounded(S[k[:-5]+'10_12_1']['end'])])
 if z['period'].startswith('m') or z['period']=='holdout':
  if m not in ['X','Y']:months.append([z['from'][:7],m,names[m]]+getrow(z,'n w wr net end dd cost slippage funding reb65 tp minTp flip flipNet')+[k])
 if z['period'] not in ['full','holdout','joint']:continue
 for e in sorted(set(i['why'] for i in a if i['kind']=='range')):
  r=[i for i in a if i['why']==e and i['kind']=='range']
  exits.append(meta+[e,len(r),sum(f(i)>0 for i in r),rounded(agg(r)),rounded(agg(r,'fee')),rounded(agg(r,'slip'))])
 if m not in ['X','Y']:
  for i in a:
   if i['kind']!='range':continue
   events.append([m,i['asset'],'多' if i['side']=='1' else '空',i['signal'],i['entryTime'],i['exitTime'],i['why']]+getrow(i,'entry exit low high stop take margin N goal gross fee slip funding net reversal')+[k])
 if z['period']=='full' and m=='S':
  for v in a:
   if v['why']=='SL':
    annotations.append((f(v,'stop')-f(v,'extreme'))*f(v,'side')>=0)
for m in models[:7]:
 allm=[r for r in months if r[1]==m];assert len(set(r[0] for r in allm))==len(allm)==13
 good=[r for r in allm if r[3]>=40 and r[5]>=75]
 hist=[v for (g,i,t),v in ws.items() if i==m and g=='hist']
 assert len(hist)==191
 comp=[f(v)-f(ws['hist','A',v['start']]) for v in hist]
 summary.append([m,names[m],len(allm),sum(i[6]>0 for i in allm),sum(i[3]>=40 for i in allm),sum(i[5]>=75 for i in allm),len(good),rounded(st.median(i[6] for i in allm)),rounded(min(i[6] for i in allm)),rounded(max(i[6] for i in allm))])
 win.append([m,names[m],len(hist),sum(f(v)>0 for v in hist),sum(d>1e-6 for d in comp),sum(abs(d)<=1e-6 for d in comp),sum(d< -1e-6 for d in comp),rounded(st.median(f(v) for v in hist)),rounded(min(f(v) for v in hist)),rounded(max(f(v) for v in hist))])
write('全情景','区间 编号 策略 单边费用bp 单边滑点bp 延迟分钟 开仓 净胜 胜率百分比 净利 余额 平均净利 最大回撤百分比 最低权益 毛利 手续费 滑点 资金费 返60余额 返65余额 持仓时间百分比 止盈 最低止盈 震荡开单 震荡净胜 震荡净利 六小时内再开 六小时内反手 反手净利 形态数 忙碌 价格 失效距离 空间不足 止盈下限 低于摩擦 震荡成交 被拒 信号索引',rows)
write('100倍主对照','编号 策略 笔数 净胜 胜率百分比 净利 余额 最大回撤百分比 毛利 手续费 滑点 资金费 返65余额 反手次数 反手净利 双倍成本余额',first)
write('每月重启','月份 编号 策略 开仓 净胜 胜率百分比 净利 余额 最大回撤百分比 手续费 滑点 资金费 返65余额 止盈 最低止盈 反手 反手净利 账本键',sorted(months))
write('分月汇总','编号 策略 完整月 盈利月 至少40单月 胜率至少75月 同时达标月 净利中位 最差月 最好月',summary)
write('15天比较','编号 策略 窗口数 盈利 胜原版 平原版 负原版 净利中位 最差净利 最好净利',win)
write('震荡退出','区间 编号 策略 原因 笔数 净胜 净利 手续费 滑点',exits)
write('震荡逐笔','编号 币种 方向 信号 入场 退出 原因 入价 出价 下沿 上沿 止损 目标 保证金 仓位 止盈下限 毛利 费用 滑点 资金费 净利 六小时反手 账本键',sorted(events,key=lambda i:(i[4],i[0],i[1])))
print('PASS 100x',len(S),'scenarios',sum(len(a) for a in trades.values()),'trade rows',len(ws),'windows',matched,'identical controls')
print('S SL inside previous wick',sum(annotations),'of',len(annotations))
for i in summary:print(*i)
for i in win:
 if i[0] in ('A','AS','AT'):print(*i)
