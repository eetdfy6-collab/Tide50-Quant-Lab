from pathlib import Path
import os,sys,csv,json,io,statistics as stats,hashlib,collections as c
from datetime import datetime as dt
os.chdir(Path(__file__).resolve().parent)
def get(p):
 with open(p,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def n(z,k='net'):return float(z[k])
def fmt(x):return round(float(x),4)
def dump(name,header,rows):
 p=Path(name);b=io.StringIO(newline='');w=csv.writer(b)
 w.writerow(header.split());w.writerows(rows);data=b.getvalue().encode('utf-8-sig')
 if not p.exists() and '--save' in sys.argv:p.write_bytes(data)
 assert p.read_bytes()==data and len(get(p))==len(rows)
def close(x,y,tol=3e-6):assert abs(x-y)<tol,(x,y)
def agg(lst):return len(lst),sum(n(i)>0 for i in lst),fmt(sum(n(i) for i in lst))
labels={'hist':'开发','fresh':'1-2月','march':'3月','april':'4月','may':'5月'}
period={'hist':'full','fresh':'joint','march':'holdout','april':'holdout','may':'holdout'}
summary=[];monthly=[];setups=[];compare=[];sensitivity=[];nights=[]
S={};B={};D={};W={};nr=0;nt=0;nn=0
for base in [Path('.'),Path('step2')]:
 for f in sorted(base.glob('*-stats.csv')):
  file=str(f)[:-10]
  book=c.defaultdict(list)
  for z in get(file+'-orders.csv'):book[z['k']].append(z)
  daily=json.loads(Path(file+'-daily.json').read_text(encoding='utf8'))
  rs=get(f);assert set(daily)==set(i['k'] for i in rs)==set(book)
  for z in rs:
   k=z['k'];a=book[k];nr+=1;nt+=len(a)
   assert not z['riskStop'] and len(a)==int(z['n']) and sum(n(i)>0 for i in a)==int(z['w'])
   close(sum(daily[k].values()),n(z));close(n(z)+100,n(z,'eq'))
   for m,b in [('feeCost','fee'),('slipCost','slip'),('fund','fund'),('net','net')]:close(n(z,m),sum(n(i,b) for i in a))
   for i in a:
    close(n(i,'gross')-n(i,'fee')-n(i,'slip')+n(i,'fund'),n(i))
    assert n(i,'margin')<=n(i,'before')*.05+1e-7 and i['asset'] in ('BTCUSDT','ETHUSDT') and int(i['other']) in (0,1)
    close(n(i,'margin')*int(z['lev']),n(i,'notional'))
    close(max(4,n(i,'margin')*.8),n(i,'goal'))
    if i['reason'] in ['LOCK','TP']:assert n(i)>=n(i,'goal')-1e-8
   active={}
   for i in sorted(a,key=lambda q:q['entryTime']):
    active={s:t for s,t in active.items() if t>i['entryTime']}
    assert i['asset'] not in active and len(active)<2 and i['signal']<i['entryTime']<=i['exitTime']
    active[i['asset']]=i['exitTime']
   if k in S:assert S[k]==z and a==B[k] and daily[k]==D[k];continue
   S[k]=z;B[k]=a;D[k]=daily[k]
   if z['period'] not in (period[z['section']],'six'):continue
   label=labels[z['section']] if z['period']!='six' else '6-11月'
   meta=[label,z['lev'],z['model']]
   summary.append(meta+[z['fee'],z['slip'],z['delay'],z['n'],z['w']]+[fmt(z[j]) for j in ['wr','net','eq','dd','feeCost','slipCost','fund','eq60','eq65']]+[z['tps'],z['minTp'],z['under'],k])
   if not k.endswith('_5_6_1') or label=='6-11月':continue
   for month in sorted(set(i['entryTime'][:7] for i in a)):
    vals=[i for i in a if i['entryTime'].startswith(month)]
    monthly.append(meta+[month,'不完整' if month=='2026-12' else '完整',*agg(vals),fmt(100*agg(vals)[1]/len(vals)),k])
   for kind in sorted(set(i['kind'] for i in a)):
    vals=[i for i in a if i['kind']==kind]
    setups.append(meta+[kind,*agg(vals),k])
   basekey=k.replace('_'+z['model']+'_','_A_')
   day={t:v-D[basekey][t] for t,v in daily[k].items()};gain=n(z)-n(S[basekey])
   close(sum(day.values()),gain)
   best=max(day,key=day.get)
   sensitivity.append(meta+[fmt(gain),best,fmt(day[best]),fmt(gain-day[best]),fmt(gain-sum(sorted(day.values(),reverse=True)[:2])),k])
   if z['model']=='A':continue
   def key(i):return (i['asset'],i['setup'],i['d'])
   aa={key(i):i for i in B[basekey]};bb={key(i):i for i in a}
   assert len(aa)==len(B[basekey]) and len(bb)==len(a)
   for h in sorted(set(aa)|set(bb),key=lambda q:(q[1],q[0],q[2])):
    u,v=aa.get(h,{}),bb.get(h,{})
    if u and v and all(u[j]==v[j] for j in ['exitTime','entryTime','reason','kind']):continue
    compare.append(meta+list(h)+[i.get(j,'') for i in [u,v] for j in ['kind','entryTime','exitTime','reason','net']]+[fmt(float(v.get('net',0))-float(u.get('net',0))),k])
 for f in sorted(base.glob('*-15d.csv')):
  for z in get(f):
   nn+=1
   assert not z['breach']
   key=(z['section'],z['lev'],z['model'],z['start'])
   if key in W:assert W[key]==z
   W[key]=z
for f in sorted(Path('.').glob('*-nights.csv')):
 for z in get(f):
  assert int(z['checks'])==90 and int(z['priceCandidates'])>=int(z['entrySignals'])>=int(z['opens'])>=0
  nights.append(list(z.values()))
nights.sort(key=lambda r:r[1])
assert len(nights)==len(set(n[1] for n in nights))==352
output=[]
for section,l,m in sorted(set(k[:3] for k in W)):
 a=[v for k,v in W.items() if k[:3]==(section,l,m)]
 nets=[n(x) for x in a];diffs=[n(x)-n(W[section,l,'A',x['start']]) for x in a]
 output.append([labels[section],l,m,len(a),sum(v>0 for v in nets),sum(v>1e-7 for v in diffs),sum(abs(v)<=1e-7 for v in diffs),sum(v< -1e-7 for v in diffs),fmt(stats.median(nets)),fmt(min(nets)),fmt(max(nets)),fmt(max(n(x,'dd') for x in a)),sum(int(i['under']) for i in a)])
meta='区段 杠杆 版本 '
dump('策略对照.csv',meta+'单边费用bp 单边滑点bp 延迟分钟 单量 净胜 净胜率百分比 净利 余额 最大回撤百分比 手续费 滑点 资金费净额 假设返60期末 假设返65期末 主动止盈笔数 最低主动止盈 跟踪低于门槛 账本键',sorted(summary))
dump('按月开仓.csv',meta+'开仓月 月份性质 笔数 净胜 归于开仓月的已结净利 胜率百分比 账本键',sorted(monthly))
dump('信号分类.csv',meta+'信号 笔数 净胜 净利 账本键',sorted(setups))
dump('同信号差异.csv',meta+'品种 原始信号 方向 A类型 A入场 A离场 A退出 A净利 对比类型 对比入场 对比离场 对比退出 对比净利 两次净利差 账本键',sorted(compare))
dump('单日依赖.csv',meta+'相对A收益差 最大贡献日 当日权益差 账面剔除首日贡献后差 账面剔除前二贡献后差 账本键',sorted(sensitivity))
dump('同日启动15天.csv',meta+'时段数 盈利次数 胜A 平A 负A 净利中位数 最差净利 最好净利 最大回撤百分比 跟踪低于门槛',output)
dump('同时间夜盘.csv','时段 首根收盘 最后检查 检查数 价格候选 信号 开仓',nights)
print('verified',nr,'runs',len(S),'unique',nt,'rows',sum(map(len,B.values())),'unique ledger rows',nn,'windows',len(W),'unique')
print('overnight',len(nights),'no price/no signal/no fill',*[sum(int(z[i])==0 for z in nights) for i in [4,5,6]])
for s in output:
 if s[0] in ['开发','5月','1-2月'] and s[1]=='30' and s[2] in 'ADFG':print(*s)
controls=0;matched=0
for sec in ['hist','march','april']:
 older=c.defaultdict(list)
 for old in get('archive/checked-'+sec+'-orders.csv'):older[old['k']].append(old)
 for k,z in S.items():
  if z['model'] not in 'AB' or z['section']!=sec or z['period'] not in ('full','six','holdout'):continue
  old=older[k.replace('_A_','_pull_').replace('_B_','_base_')]
  assert len(old)==len(B[k])
  for a,b in zip(old,B[k]):
   assert (a['s'],a['dir'],a['entryTime'],a['exitTime'],a['why'])==(b['asset'],b['d'],b['entryTime'],b['exitTime'],b['reason'])
   close(n(a),n(b),1e-5);matched+=1
  controls+=1
assert controls==80
print('PASS reference',controls,matched)
print('PASS')
