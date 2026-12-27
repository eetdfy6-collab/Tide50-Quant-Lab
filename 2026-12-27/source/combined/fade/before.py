from pathlib import Path
import sys
p=Path('fade/audit.py').read_text('utf8')
exec(compile(p[:p.index('records=[];')],'fade/audit.py','exec'))
from common import load,years,avg,wins,group,export
base=[r for r in load('交易')if r['n']=='U' and r['g']in years and r['type']=='fast']
result=[];market=[];summary=[]
for g in years:
 b=sorted([r for r in base if r['g']==g],key=lambda r:r['signal'])
 lo=idx(b[0]['start']);end=idx(b[0]['end'])
 assert np.isfinite(em[lo:end]).all() and (em[lo:end]>0).all()
 events=[]
 for j in range(lo+315,end-180,15):
  if events and j-events[-1][0]<180:continue
  edge=em[j-315:j-15,2].min()
  if em[j-1,3]>=edge:continue
  x=em[j+6,0];y=em[j+180,0]
  events.append((j,int(y<x)))
  market.append(dict(段=g,信号=on(j),前低=edge,信号收盘=em[j-1,3],开始=on(j+6),结束=on(j+180),六分标记=x,三小时标记=y,下跌=int(y<x)))
 for r in b:
  t=idx(r['signal']);assert t+180<end
  history=[a for a in events if t-30*1440<=a[0] and a[0]+180<t]
  n=len(history);down=sum(a[1] for a in history)
  tag='不足' if n<10 else '放行' if down>n/2 else '预警'
  result.append(dict(段=g,信号=r['signal'],最晚观察结束=on(history[-1][0]+180) if n else '',市场事件=n,曾下跌=down,历史比例=down/n if n else None,分类=tag,原仍持有=int(idx(r['exit'])>t+6),后续下跌=int(em[t+180,0]<em[t+6,0]),等额净额=float(r['fixed']),原单净额=float(r['net'])))
assert len(result)==76 and sum(r['原仍持有']for r in result)==69
ref={r['信号']:r['后续']for r in load('方向与退出')}
for r in result:
 if r['原仍持有']:assert r['后续下跌']==(ref[r['信号']]=='跌')
for k in ('全样本','仍持有'):
 for g in years+['四段']:
  x=[r for r in result if (g=='四段'or r['段']==g) and (k=='全样本'or r['原仍持有'])]
  for name in ['放行','预警','不足']:
   z=[r for r in x if r['分类']==name]
   summary.append(dict(样本=k,段=g,分类=name,笔数=len(z),下跌=sum(i['后续下跌'] for i in z),下跌率=avg(z,'后续下跌'),盈利=wins(z,'等额净额'),等额均额=avg(z,'等额净额')))
for n,b in [('市场下破样本',market),('前置判定',result),('前置汇总',summary)]:export(n,b)
print('PASS before signal',len(market),len(result),len(summary))
