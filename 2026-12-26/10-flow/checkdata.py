from common import *
from bisect import bisect_right
from collect import dur
from statistics import median
M=60000
def near(x,y,tol=1e-6):assert abs(x-y)<tol,(x,y)
a=rd('out/features.csv')
tape=Path('prior/archive/prior/base/prior/frozen/base/archive/frozen/core/inputs/wave100')
audit=[];snap=[]
for s in ['BTC','ETH']:
 # OI and price volume are checked independently of the JS loader.
 series=read(tape/'prior'/(s+'.json'));active={z[0]:z[5] for z in series}
 for folder in [tape.parents[1]/'forward',Path('prior/fresh')]:
  r=read(folder/(s+'.json'))
  for j,v in enumerate(r['deals']):
   t=r['start']+j*M
   if t in active:near(active[t],v[4])
   active[t]=v[4]
 minT=min(active)
 for p in ['5m','15m','30m','1H','4H']:
  step=dur[p]*M
  q=read('public/'+s+'-flow-'+p+'.series')
  oi=read('public/'+s+'-oi-'+p+'.series')
  assert [z[0] for z in oi]==[z[0] for z in q]
  times=[int(r[0])+step for r in q];n=0;bad=0;exact=0
  assert len(times)==len(set(times)) and all(y-x==step for x,y in zip(times,times[1:]))
  for u,r in zip(times,q):
   if u-step<minT:continue
   v=sum(active[t] for t in range(u-step,u,M))
   gap=abs(v-float(r[1])-float(r[2]));pct=gap/max(1,v)*100
   if pct>.1:bad+=1;audit.append([s,p,cn(u-step),v,float(r[1])+float(r[2]),pct])
   exact+=int(gap<1e-5);n+=1
  if p!='4H':
   c=next(r for r in rd('out/coverage.csv') if r['p']==p and r['s']==s+'USDT')
   assert bad==int(c['bad']) and n==int(c['count']) and exact==int(c['exact'])
  f=[v for v in a if v['s']==s+'USDT' and v['p']==p]
  for v in f:
   k=bisect_right(times,int(v['t']))-1-int(v['lag'])
   assert k>=2 and times[k]==int(v['end']) and times[k]<=int(v['t'])-step*int(v['lag'])
   sell,buy=map(float,q[k][1:3])
   near(float(v['delta']),buy-sell);near(float(v['buy']),buy);near(float(v['sell']),sell)
   near(float(v['cvd']),sum(float(b[2])-float(b[1]) for b in q[k-2:k+1]))
   near(float(v['oi']),float(oi[k][1]));near(float(v['chg']),100*(float(oi[k][1])/float(oi[k-1][1])-1))
   assert int(v['J'])==int(int(v['d'])*(buy-sell)<0 and float(v['dirMove'])>0 and float(v['chg'])<0)
  snap.append([s,p,n,exact,bad,len(f)])
table('成交量逐段核查','币种 周期 开始时间 原分钟成交张数 主动总张数 相对差百分比',audit)
table('独立数据复算','币种 周期 核对区间 一致 量差超千分之一 信号数含滞后',snap)
print('PASS market',sum(x[2] for x in snap),'candles',sum(x[-1] for x in snap),'signals')
