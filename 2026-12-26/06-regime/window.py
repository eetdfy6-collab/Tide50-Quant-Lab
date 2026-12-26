from common import *
from datetime import datetime as dt,timedelta as td
import statistics as st,collections as co
c=co.defaultdict(list);u=rd('out/full-windows.csv')
old={(v['model'],v['cost'],v['from']):v for v in rd('prior/out/30days.csv')}
N=['W','PW','T','I','C','B','D','TZ','PZ'];M=['base','double'];modes={'base':'基准','double':'双倍成本'}
z=0;raw=[]
for r in u:
 n,m=r['n'],r['mode']
 assert dt.fromisoformat(r['from'])+td(days=30)==dt.fromisoformat(r['until'])
 for k in 'low cash net dd'.split():r[k]=float(r[k])
 assert abs(r['net']+100-r['cash'])<.000001 and 0<r['low']<=min(100,r['cash'])+.000001
 assert 0<=int(r['w'])<=int(r['count'])
 if n in ['W','PW'] and r['from']>='2025-05-01':
  o=old[n,m,r['from']]
  assert int(o['opens'])==int(r['count']) and int(o['wins'])==int(r['w']) and abs(float(o['pnl'])-r['net'])<.000001 and abs(float(o['dd'])-r['dd'])<.000001
  z+=1
 c[n,m].append(r)
 raw.append([n,modes[m],r['from'],r['until'],int(r['count']),int(r['w']),r['cash'],r['net'],r['low'],r['dd']])
assert len(u)==633*len(N)*len(M) and z==2288
rows=[];compare=[];blocks=[]
for m in M:
 for n in N:
  a=c[n,m]
  assert [r['from'] for r in a]==[(dt(2025,3,1)+td(days=j)).strftime('%Y-%m-%d %H:%M') for j in range(633)]
  for label,sub in [('全期',a),('每30天启动',a[::30]),('仅新增两个月',[r for r in a if r['until']<='2025-05-01 00:00'])]:
   vals=[r['cash'] for r in sub];lows=[r['low'] for r in sub]
   rows.append([label,n,modes[m],len(sub),sum(t>100 for t in vals),sum(t<100 for t in vals),sum(int(r['count'])==0 for r in sub),st.median(vals),min(vals),sub[vals.index(min(vals))]['from'],min(lows),sub[lows.index(min(lows))]['from'],sum(t<70 for t in lows),sum(t<50 for t in lows),max(int(r['count']) for r in sub),sum(int(r['count'])>=40 and 4*int(r['w'])>=3*int(r['count']) for r in sub)])
   if label=='全期':print(n,m,*rows[-1][4:9],min(lows),rows[-1][12])
  for other in ['PW','W']:
   for label,step in [('全部窗口',1),('固定不重叠',30)]:
    diff=[r['net']-v['net'] for r,v in zip(a[::step],c[other,m][::step])]
    compare.append([label,n,other,modes[m],len(diff),sum(x>1e-6 for x in diff),sum(abs(x)<=1e-6 for x in diff),sum(x<-1e-6 for x in diff),st.median(diff),st.mean(diff),min(diff),max(diff)])
  for r in a[::30]:blocks.append([n,modes[m],r['from'],r['until'],r['count'],r['w'],r['cash'],r['low'],r['dd']])
table('30天逐日重启','编号 情景 开始 结束 笔数 净胜 期末 净利 最低权益 最大回撤百分比',raw)
table('30天风险','范围 编号 情景 窗口 盈利 亏损 无开单 期末中位 最差期末 最差起日 最低权益 最低起日 低于70 低于50 最多开单 同达标',rows)
table('同日开跑比较','范围 编号 对照 成本 总数 胜 平 负 净利差中位 净利差均值 最小差 最大差',compare)
table('30天无重叠复核','编号 情景 开始 结束 笔数 净胜 期末 最低权益 最大回撤百分比',blocks)
print('PASS paired 30D',len(u),z)
