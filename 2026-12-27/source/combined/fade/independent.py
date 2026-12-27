"""Independent streaming recomputation of finished market events and pre-entry percentages."""
from pathlib import Path
import sys
p=Path('fade/audit.py').read_text('utf8')
exec(compile(p[:p.index('records=[];')],'fade/audit.py','exec'))
from common import load,years,group
from collections import deque
signals=group(load('前置判定'),lambda r:r['段'])
samples=group(load('市场下破样本'),lambda r:r['段'])
count=0
for g in years:
 b=next(r for r in load('账户')if r['n']=='U'and r['g']==g)
 lo,hi=idx(b['start']),idx(b['end'])
 bars15=em[lo:hi].reshape(-1,15,4)
 below=bars15[:,:,2].min(axis=1)
 cases={idx(i['信号']):i for i in signals[g]}
 active=None;closed=deque();done=0
 for num,v in enumerate(bars15):
  t=lo+15*(num+1)
  while closed and closed[0][0]<t-43200:closed.popleft()
  if t in cases:
   i=cases.pop(t);n=len(closed);dn=sum(v for u,v in closed)
   assert int(i['市场事件'])==n and dn==int(i['曾下跌'])
   assert i['分类']==('不足'if n<10 else '放行'if dn>n/2 else '预警')
   if n:assert on(closed[-1][0]+180)==i['最晚观察结束']
  if active is not None and t==active+180 and t<hi:
   down=int(em[t,0]<em[active+6,0]);closed.append((active,down))
   y=samples[g][done];assert (on(active),down)==(y['信号'],int(y['下跌']))
   done+=1;active=None
  if active is None and num>=20 and v[-1,3]<min(below[num-20:num]):active=t
 assert not cases and done==len(samples[g]);count+=done
print('PASS chronological observation',count,sum(map(len,signals.values())))
