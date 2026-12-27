from stats import *
from datetime import datetime,timedelta
clock=datetime.fromisoformat
track={(i['窗口'],i['币'],i['信号'],i['开仓']):i for i in load('持有诊断') if i['时长']=='180'}
detailed=[]
for g in years:
 hist=defaultdict(list)
 for i in sorted(fetch(g,'U'),key=lambda i:(i['signal'],i['s'])):
  if i['type'] not in ('fast','breakout','wait') or i['d']!='-1':continue
  j=track[g,i['s'][:3],i['signal'],i['entry']]
  assert j['类型']==i['type']
  q=hist[i['分类']]
  obs=sorted([a for a in q if a[0]<clock(i['signal'])])[-5:]
  score=st.mean(a[1] for a in obs) if len(obs)==5 else None
  label='预热' if score is None else '预警' if score<=0 else '放行'
  val=None if j['剔除']=='1' else float(j['信号净'])
  detailed.append(dict(年=g,类型=i['分类'],信号=i['signal'],开仓=i['entry'],上次样本结束=obs[-1][0].isoformat(' ',timespec='minutes') if obs else '',历史数=len(obs),历史均值=score,状态=label,P准入=i['P准入'],本次三小时=val,折算净额=float(i['fixed']),原单净额=float(i['net'])))
  if val is not None:q.append((clock(i['entry'])+timedelta(hours=3),val))
assert len(detailed)==302
rows=[]
for g in years+['合计']:
 b=[r for r in detailed if r['年']==g or g=='合计']
 for kind in ['全部','P保留','P排除','BTC等反弹空','ETH普通空','ETH快速空']:
  c=[r for r in b if kind=='全部' or r['类型']==kind or kind=='P保留' and r['P准入']=='1' or kind=='P排除' and r['P准入']=='0']
  for label in ['预热','预警','放行']:
   x=[r for r in c if r['状态']==label]
   if not x:continue
   y=[r for r in x if r['本次三小时'] is not None]
   d=dict(年=g,筛选=kind,状态=label,笔数=len(x),盈利=sum(r['折算净额']>0 for r in x),亏损=sum(r['折算净额']<0 for r in x),折算均值=avg(x,'折算净额'),折算合计=tot(x,'折算净额'),有效数=len(y),三小时均值=avg(y,'本次三小时'))
   rows.append(d)
   if kind=='全部' or g=='合计':print(*[round(i,3) if isinstance(i,float) else i for i in d.values()])
export('预警明细',detailed);export('预警分析',rows)
print('PASS observation',len(detailed),len(rows))
