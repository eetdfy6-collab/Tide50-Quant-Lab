from pathlib import Path
import sys
src=Path('peer/audit.py').read_text('utf8')
exec(compile(src[:src.index('steps=[idx')],'peer/audit.py','exec'))
# Rebuild minute observations and cost/position contributions at the peak and trough.
def draw(a,b):
 n=idx(a['end'])-idx(a['start']);st0=idx(a['start'])
 cash=np.zeros(n+1);flt=np.zeros(n+1);diff=np.zeros(n+1)
 for r in b:
  t,u=idx(r['entry']),idx(r['exit']);s=r['s'];m,_,rates,_=bars[s];q=r['q'];f=.001 if r['n'].endswith('2') else .0005
  i,j=t-st0,u-st0
  cash[i]-=abs(q)*r['entryPrice']*f
  cash[j]+=q*(r['exitPrice']-r['entryPrice'])-abs(q)*f*r['exitPrice']
  flt[i:j]+=q*(m[t:u,0]-r['entryPrice'])
  for k in range(t-t%480+480,u+1,480):cash[k-st0]-=q*rates[k]*m[k-1,3]
  if j<n:diff[j]+=q*(m[u,0]-r['exitPrice'])+abs(q)*f*r['exitPrice']
 after=100+np.cumsum(cash)+flt
 before=after+diff;mid=after.copy()
 for i in b:
  t=idx(i['entry'])-st0
  if i['s']=='ETHUSDT':mid[t]=i['eq']
  before[t]=max(before[t]-diff[t],i['eq'])+diff[t]
 # The pre-entry balance also matters if a fill is immediately favorable.
 for r in sorted(b,key=lambda r:r['s'],reverse=True):
  j=idx(r['entry'])-st0;before[j]=r['eq']+diff[j]
 series=np.stack([before,mid,after],axis=1).ravel()
 peak=np.maximum.accumulate(series)
 k=int(np.argmax(1-series/peak));j=int(series[:k+1].argmax())
 near(100*(1-series[k]/series[j]),a['dd']);near(series[-1],a['eq'])
 def contrib(r,step):
  t=st0+step//3;stage=step%3
  s=r['s'];q=r['q'];u=idx(r['entry']);v=idx(r['exit'])
  if t<u or t==u and (stage==0 or stage==1 and s=='ETHUSDT'):return 0
  if t>v or t==v and (stage>0 or t==st0+n):return r['net']
  m,_,rates,_=bars[s];fee=.001 if r['n'].endswith('2') else .0005
  return q*(m[t,0]-r['entryPrice'])-abs(q)*fee*r['entryPrice']-sum(q*rates[w]*m[w-1,3] for w in range(u-u%480+480,t+1,480))
 items=[]
 for r in b:
  val=contrib(r,k)-contrib(r,j)
  if abs(val)>1e-9:items.append(dict(区间=a['g'],规则=a['n'],币=r['s'][:3],方向='多' if r['d']==1 else '空',类型=r['type'],开仓=r['entry'],平仓=r['exit'],贡献=val,退出=r['why']))
 near(sum(r['贡献'] for r in items),series[k]-series[j])
 row=dict(区间=a['g'],规则=a['n'],峰值时刻=on(st0+j//3),峰值=series[j],谷底时刻=on(st0+k//3),谷底=series[k],回撤=a['dd'],减少=series[j]-series[k],涉及交易=len(items))
 for s in ['BTC','ETH']:
  for d in ['多','空']:row[s+d]=sum(r['贡献'] for r in items if r['币']==s and r['方向']==d)
 return row,items
data=[];detail=[]
for g in ('carry','y23','y24'):
 z=read(out/('out/carry.json' if g=='carry' else g+'.json'))
 for a in z['accounts']:
  if a['n'] not in ('A','B','Z','X','A2','B2'):continue
  d,t=draw(a,[r for r in z['trades'] if r['id']==a['id']]);data.append(d);detail.extend(t)
for g in ('carry','y23','y24'):
 z=read(out/'short'/(g+'.json'))
 for a in z['accounts']:
  if a['n'] not in ('G','G2','D'):continue
  d,t=draw(a,[r for r in z['trades'] if r['id']==a['id']]);data.append(d);detail.extend(t)
export('最大回撤拆解',data);export('回撤期间逐单',detail)
print('PASS drawdown',len(data),len(detail))
