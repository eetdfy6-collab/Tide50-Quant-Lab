from pathlib import Path
import sys
src=Path('regime/audit.py').read_text('utf8')
exec(compile(src[:src.index('def audit(')],'regime/audit.py','exec'))
from collections import Counter
import statistics
def keysym(s):return 'BTCUSDT' if s.startswith('BTC') else 'ETHUSDT'
def label(d):return '同涨' if d==1 else '同跌' if d==-1 else '分化'
def hh(r,h,w=24):return r[h-w*60:h]
@lru_cache(None)
def arr(s):
 m,v,f,_=bars[s]
 bad=np.zeros(len(m)+1,dtype=np.int32)
 for j in empty[s]:bad[j+1]=1
 cum=np.zeros(len(m)+1)
 for k,x in f.items():
  if 0<k<len(m) and np.isfinite(m[k-1,3]):cum[k]=x*m[k-1,3]
 return v[:,0],bad.cumsum(),cum.cumsum()
def forward(s,d,entries,dur,end):
 opens,bad,cum=arr(s)
 t=np.asarray(entries);u=t+dur
 safe=u<end
 j=t[safe];k=u[safe]
 valid=(bad[k+1]-bad[j])==0
 j=j[valid];k=k[valid]
 x,y=opens[j],opens[k]
 assert np.isfinite(x+y).all()
 q=500/(x*(1+d*.0006))
 gross=q*d*(y-x)
 net=d*q*(y*(1-d*.0006)-x*(1+d*.0006)-(cum[k]-cum[j]))-.0005*q*(x*(1+d*.0006)+y*(1-d*.0006))
 return gross,net,len(t)-len(j)
details=[];summary=[];hours=[]
for file in ['y23','y24','years','recent']:
 z=read(out/'out'/(file+'.json'))
 for a in z['accounts']:
  g=a['g']
  if a['n']!='U' or g not in ('y23','y24','y25','y26','recent'):continue
  lo,hi=map(idx,[a['start'],a['end']])
  stock=[i for i in z['trades'] if i['id']==a['id']]
  decisions={(i['s'],i['signal']):i for i in z['decisions'] if i['id']==a['id']}
  for s in bars:
   m=bars[s][0];hht=np.arange(lo,hi,60)
   ds=np.array([np.sign(bars[coin][0][hht-1,3]-bars[coin][0][hht-72*60-1,3]) for coin in bars]).T
   joint=np.where(ds[:,0]==ds[:,1],ds[:,0],0)
   r=np.arange(lo-96*60,hi-60,60)
   amp=m[r[:,None]+np.arange(60)].reshape(-1,60,4)
   from numpy.lib.stride_tricks import sliding_window_view as swv
   widths=(swv(amp[:,:,1].max(axis=1),24).max(axis=1)-swv(amp[:,:,2].min(axis=1),24).min(axis=1))/amp[:-23,0,0]
   wave=widths[72:]>=np.median(np.array([widths[j:j+len(hht)] for j in (0,24,48)]),axis=0)
   for h in range(96):
    if g not in ['y23','y24']:break
    b=measure2(s,int(hht[h]),24);joint[h]=b[1];wave[h]=b[5]>=b[6]
   assert len(wave)==len(hht)
   prices=m[lo:hi,3];ref=m[lo,0];peak=np.maximum.accumulate(prices)
   hours.append(dict(窗口=g,币=s[:3],时数=len(hht),首价=ref,末价=prices[-1],标记涨跌=100*(prices[-1]/ref-1),同涨占比=100*np.mean(joint==1),同跌占比=100*np.mean(joint==-1),分化占比=100*np.mean(joint==0),振幅不缩占比=100*np.mean(wave),最大价格回撤=100*np.max(1-prices/peak)))
   grid=np.arange(lo+15,hi,15)
   gridh=(grid-lo)//60
   for i in stock:
    if i['s']!=s:continue
    t=idx(i['signal']);j=idx(i['entry']);d=i['d'];delay=j-t;h=(t-lo)//60;obs=decisions[s,i['signal']]
    assert joint[h]==obs['d72'] and wave[h]==(obs['current']>=obs['median'])
    match=grid[(joint[gridh]==joint[h])&(wave[gridh]==wave[h])]+delay
    for dur in (60,180,720):
     gross,net,miss=forward(s,d,[j],dur,hi)
     bg,bn,skip=forward(s,d,match,dur,hi)
     assert len(bn)>0 or miss
     p=dict(窗口=g,币=s[:3],方向=d,类型=i['type'],信号=i['signal'],开仓=i['entry'],延迟=delay,环境=label(joint[h]),振幅不缩=int(wave[h]),P准入=int(wave[h] and joint[h]*d>=0),时长=dur,有效格点=len(bn),排除格点=skip,剔除=miss,信号毛=None,信号净=None,同环境净=None,相对同环境=None)
     if not miss:p.update(信号毛=gross[0],信号净=net[0],同环境净=bn.mean(),相对同环境=net[0]-bn.mean())
     details.append(p)
  for dur in (60,180,720):
   for name,cond in [('全部',lambda i:True),('快空',lambda i:i['类型']=='fast'),('普通空',lambda i:i['类型']=='breakout'),('BTC等反弹空',lambda i:i['类型']=='wait'),('P保留',lambda i:i['P准入']),('P过滤',lambda i:not i['P准入'])]:
    t=[i for i in details if i['窗口']==g and i['时长']==dur and cond(i)];b=[i for i in t if not i['剔除']]
    avg=lambda k:statistics.mean(r[k] for r in b) if b else None
    summary.append(dict(窗口=g,分类=name,时长=dur,原数=len(t),有效=len(b),剔除=len(t)-len(b),信号毛均=avg('信号毛'),信号净均=avg('信号净'),匹配净均=avg('同环境净'),相对同环境=avg('相对同环境'),净胜率=100*sum(i['信号净']>0 for i in b)/len(b) if b else None))
for name,rows in [('持有诊断',details),('持有汇总',summary),('行情背景',hours)]:export(name,rows)
print('PASS paths',len(details),len(summary),len(hours),sum(i['剔除'] for i in details))
