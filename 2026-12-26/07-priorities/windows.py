from common import *
import statistics as st,collections as co,datetime as dt
u=rd('out/all-windows.csv')+rd('out/eb-windows.csv');v=co.defaultdict(list)
for z in u:
 for k in ('net','low','dd'):z[k]=float(z[k])
 assert z['low']>0 and z['low']<=min(100,100+z['net'])+.000001
 assert dt.datetime.fromisoformat(z['to'])-dt.datetime.fromisoformat(z['from'])==dt.timedelta(days=30)
 v[z['n'],z['mode']].append(z)
assert len(v)==16 and len(u)==692*16
a=[];pair=[]
for (n,m),records in v.items():
 assert [q['from'] for q in records]==[(dt.datetime(2025,1,1)+dt.timedelta(days=i)).strftime('%Y-%m-%d %H:%M') for i in range(692)]
 for j,label in [(1,'逐日'),(30,'无重叠')]:
  part=records[::j];ends=[r['net']+100 for r in part];lows=[r['low'] for r in part]
  cost='基准' if m=='base' else '双倍'
  a.append([n,cost,label,len(part),sum(x>100 for x in ends),sum(x<100 for x in ends),sum(r['count']=='0' for r in part),st.median(ends),min(ends),part[ends.index(min(ends))]['from'],min(lows),sum(x<70 for x in lows),sum(x<50 for x in lows),max(int(r['count']) for r in part)])
  diff=[r['net']-q['net'] for r,q in zip(part,v['C',m][::j])]
  pair.append([n,cost,label,len(part),sum(x>1e-6 for x in diff),sum(abs(x)<=1e-6 for x in diff),sum(x< -1e-6 for x in diff),st.median(diff),st.mean(diff)])
  if j==1:print(*a[-1])
table('首月风险','方案 成本 范围 窗口 盈利 亏损 没开单 余额中位 最差余额 最差起日 盘中最低 低于70 低于50 最多开单',a)
table('相对原版','方案 成本 范围 窗口 跑赢 持平 跑输 差额中位 差额均值',pair)
print('PASS 30D',len(u))
u=rd('out/90days.csv')
assert len(u)==48
table('90天独立复算','版本 情景 开始 结束 笔数 净胜 净利 最低权益 回撤百分比',[[q[k] for k in 'n mode from to count w net low dd'.split()] for q in u])
for n in ('C','EB','EBR'):
 seq=[float(r['net']) for r in u if r['n']==n and r['mode']=='base']
 print(n,'90D',sum(v>0 for v in seq),[round(v,2) for v in seq])
