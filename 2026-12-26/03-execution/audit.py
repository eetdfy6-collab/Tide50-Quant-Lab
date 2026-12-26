from prepare import *
from collections import Counter,defaultdict
from statistics import median,mean
import csv,io,json
def read(p):
 with open(p,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(name,h,rows):
 out=io.StringIO(newline='');w=csv.writer(out);w.writerow(h.split())
 for a in rows:assert len(a)==len(h.split()),(name,a);w.writerow(a)
 store('reports/'+name+'.csv',out.getvalue().encode('utf-8-sig'))
def N(z,k='net'):return float(z[k])
def r(x):return round(float(x),5) if x!='' else ''
def vals(z,names):return [r(z[k]) for k in names.split()]
def close(a,b,eps=.000005):assert abs(float(a)-float(b))<eps,(a,b)
def get(t,id,mode='5_6_1'):return stats[f'{t}_{id}_{mode}']
names={'A':'原版','S':'刺破收回','AS':'原版加刺破','P':'刺破后等一根','AP':'原版加延迟反手','C':'顺势再确认','CP':'再确认加延迟反手','L':'等价格改善','LP':'改善加延迟反手','E':'提前锁盈','U':'限制同向双仓','H':'先等价格再确认'}
for i in 'ACLH':names[i+'0']=names[i]+'去BTC空'
stats={};books={};days={};checks=0;matches=0;rows=[];windows=defaultdict(list);disagree=0;acc=[];exit_table=[];timeline=[];pairs=[];ctr=0
for f in sorted(Path('out').glob('*-stats.csv')):
 g=f.name.split('-')[0];b=defaultdict(list)
 for o in read('out/'+g+'-orders.csv'):b[o['key']].append(o)
 dd=json.loads(Path('out/'+g+'-daily.json').read_bytes())
 if g not in ('continuous','isolated'):
  for w in read('out/'+g+'-15d.csv'):windows[g,w['id']].append(w)
  candidates=read('out/'+g+'-confirm.csv')
  for x in candidates:
   if x['reason']=='ok':
    assert (N(x,'now')-N(x,'old'))*N(x,'d')>0 and (N(x,'low' if x['d']=='1' else 'high')-N(x,'edge'))*N(x,'d')>=0
   assert int(x['t'])-int(x['prior'])==900000
  a=Counter(v['reason'] for v in candidates);acc.append([g,len(candidates)]+[a[j] for j in ['again','stalled','mid','trend','ok']])
 for z in read(f):
  k=z['key'];id=z['id'];a=b[k];de=dd[k];period=z['period']
  assert k not in stats and z['lev']=='100' and len(a)==int(z['n']) and sum(N(o)>0 for o in a)==int(z['w'])
  if a:close(N(z,'wr'),int(z['w'])/len(a)*100)
  else:assert z['wr']==''
  for left,right in [('net','net'),('fees','fee'),('slippage','slip'),('fund','fund'),('raw','gross')]:
   close(N(z,left),sum(N(i,right) for i in a))
  close(sum(de.values()),N(z));close(100+N(z),N(z,'end'))
  for j in ('60','65'):close(N(z,'reb'+j),N(z,'end')+N(z,'fees')*int(j)/100)
  active={}
  for o in sorted(a,key=lambda v:int(v['entryMs'])):
   active={s:t for s,t in active.items() if t>int(o['entryMs'])}
   assert o['s'] not in active and len(active)<2 and int(o['entryMs'])<=int(o['exitMs'])
   active[o['s']]=int(o['exitMs'])
   assert o['setup']<=o['original']<=o['signal']<o['entryTime'] and N(o,'margin')<=.05*N(o,'before')+1e-7
   close(N(o,'q')*(N(o,'exit')-N(o,'entry'))-N(o,'fee')+N(o,'fund'),N(o))
   close(N(o,'gross')-N(o,'fee')-N(o,'slip')+N(o,'fund'),N(o))
   close(N(o,'N'),100*N(o,'margin'));close(max(4,N(o,'margin')*.8),N(o,'goal'))
   if o['reason']=='TP':assert N(o)>=N(o,'goal')-1e-7
  stats[k]=z;books[k]=a;days[k]=de
  if g not in ('continuous','isolated','hold') and id in ['A','S','AS'] and (not period.startswith('m') or z['fee']=='5'):
   checks+=1;matches+=len(a)
  rows.append([g,period,id,names[id],z['from'],z['to']]+vals(z,'fee slip delay n w wr net end dd min avg raw fees slippage fund reb60 reb65 exposure active minActive btcNet')+[k])
  if not k.endswith('_5_6_1'):continue
  if g in ('continuous','isolated') and period=='all':
   value=100;bydate=defaultdict(list)
   for t,d in sorted(de.items()):
    value+=d;bydate[t[:7]].append((t,d,value))
   for month,rs in bydate.items():
    sub=[i for i in a if i['entryTime'].startswith(month)]
    timeline.append([g,id,names[id],month,len(sub),r(rs[0][2]-rs[0][1]),r(sum(i[1] for i in rs)),r(rs[-1][2]),r(min(i[2] for i in rs))])
  if g in ('hist','hold','continuous','isolated') and period in ('full','all','joint','dev'):
   part=lambda o:'BTC等反弹空' if o['kind']=='wait' else ('震荡单' if o['kind']=='range' else o['s']+('多' if o['d']=='1' else '空'))
   for cat in sorted(set(map(part,a))):
    sub=[v for v in a if part(v)==cat]
    stop=[v for v in sub if v['reason']=='SL']
    exit_table.append([g,period,id,cat,len(sub),sum(N(v)>0 for v in sub),r(sum(N(v) for v in sub)),len(stop),sum(int(v['exitMs'])-int(v['entryMs'])<=900000 for v in stop),r(sum(N(v,'fee')+N(v,'slip') for v in sub)),r(sum(N(v,'fund') for v in sub))])
assert len(stats)==1000 and checks==144, (len(stats),checks)
save('全部对照','段 期间 编号 策略 起始 截止 费用bp 滑点bp 延迟分钟 笔数 胜 净胜率百分比 净利 期末 回撤百分比 最低权益 单均 毛利 手续费 滑点 资金费 返60期末 返65期末 持仓时间百分比 主动止盈 最小主动止盈 BTC等反弹空净利 账本键',rows)
save('震荡确认','段 刺破候选 再次越界 未向有利方向收盘 已过中点 趋势改变 通过',acc)
save('分组归因','段 期间 版本 类型 成交 净胜 净利 止损 入场15分钟内止损 费用与滑点 资金费',exit_table)
save('连续账户每月权益','段 版本 名称 月份 开仓 期初 月权益变化 期末 最低日末权益',sorted(timeline))
months=[];summaries=[];roll=[]
for m in names:
 if m.endswith('0'):continue
 monthly={}
 for k,z in stats.items():
  if z['id']!=m or not k.endswith('_5_6_1'):continue
  if m=='H':
   if z['period'] in ('dev','all'):continue
  elif z.get('g','')=='' or not (z['period'].startswith('m') or z['period']=='holdout'):continue
  mon=z['from'][:7]
  assert mon not in monthly and z['from'][8:]=='01 00:00' and z['to'][8:]=='01 00:00'
  monthly[mon]=z
  months.append([mon,m,names[m]]+vals(z,'n w wr net end dd exposure active minActive')+[r(stats[k[:-5]+'10_12_1']['end']),k])
 assert len(monthly)==15,(m,len(monthly))
 for group in ('全15月','已知13月','新增2月'):
  v=[z for mon,z in monthly.items() if group=='全15月' or (mon<'2025-11')==(group=='新增2月')]
  summaries.append([group,m,names[m],len(v),sum(N(z)>0 for z in v),sum(int(z['n'])>=40 for z in v),sum(float(z['wr'] or 0)>=75 for z in v),sum(int(z['n'])>=40 and float(z['wr'] or 0)>=75 for z in v),int(min(N(z,'n') for z in v)),int(max(N(z,'n') for z in v)),r(median(N(z) for z in v)),r(min(N(z) for z in v)),r(max(N(z) for z in v))])
 for g in ('hist','hold'):
  a=windows[g,m]
  if not a:continue
  b=windows[g,'A'];assert [x['start'] for x in a]==[x['start'] for x in b]
  dif=[N(x)-N(y) for x,y in zip(a,b)]
  roll.append([g,m,names[m],len(a),sum(N(z)>0 for z in a),sum(t>1e-6 for t in dif),sum(abs(t)<=1e-6 for t in dif),sum(t< -1e-6 for t in dif),r(median(N(z) for z in a)),r(min(N(z) for z in a)),r(max(N(z) for z in a))])
save('单月重启','月份 编号 策略 开仓 胜单 净胜率百分比 净利 期末 最大回撤百分比 持仓时间百分比 止盈 最小止盈 双倍成本期末 索引',sorted(months))
save('分月达标','分段 编号 模型 月数 盈利月份 达40笔月 达75月 同时达标月 最少笔数 最多笔数 净利中位 最差月 最好月',summaries)
save('15天对照','段 编号 模型 窗口 盈利 胜原 平原 负原 净利中位 最差 最好',roll)
for g in ['continuous','isolated']:
 for i in ['A','C','L','H']:
  z=get(g+'_all',i);ref=books[z['key']]
  pairs.append([g,i,names[i]]+vals(z,'n wr net end dd min avg fees slippage fund btcNet')+[r(get(g+'_all',i+'0')['end']),r(get(g+'_all',i,'10_12_1')['end']),r(get(g+'_all',i,'5_6_3')['end']),r(z['reb65'])])
save('核心结果','段 编号 策略 笔数 净胜率百分比 净利 期末 回撤百分比 最低权益 单均 费用 滑点 资金费 BTC空净利 删BTC空重算期末 双倍成本期末 延迟3分钟期末 返65期末',pairs)
print('PASS scenarios',len(stats),'ledger rows',sum(map(len,books.values())),'windows',sum(map(len,windows.values())),'controls',checks,'matched',matches)
for a in pairs:print(*a)
for a in summaries:
 if a[0]=='全15月' and a[1] in ('A','AP','C','H','L'):print(*a)
