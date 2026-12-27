from pathlib import Path
import csv,sys,io,json,numpy as np
from collections import defaultdict
root=Path('reclaim')
def fetch(n):
 with (root/(n+'.csv')).open(encoding='utf-8-sig',newline='') as f:
  return list(csv.DictReader(f))
def emit(p,b):
 if '--check' not in sys.argv:p.write_bytes(b)
 assert p.read_bytes()==b
def output(n,rows):
 f=io.StringIO(newline='')
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 emit(root/(n+'.csv'),f.getvalue().encode('utf-8-sig'))
def total(p,k):return sum(float(i[k]) for i in p)
raw=fetch('原手数对照')
agg=[];seed=271226
for g in ['全部','carry','y23','y24','recent']:
 for cost in ('常规','双倍'):
  for kind in ('快速','普通'):
   z=[i for i in raw if (g=='全部' or i['区间']==g) and i['成本']==cost and i['类型']==kind]
   for step in ['5','10','15','稍晚','任意']:
    hit=[i for i in z if i['首次收回'] and (step=='任意' or step==i['首次收回'] or step=='稍晚' and i['首次收回']!='5')]
    gain=[float(i['折5U改善']) for i in hit]
    days=defaultdict(list)
    for i in hit:days[i['信号'][:10]].append(float(i['折5U改善']))
    lo=hi=None
    if len(days)>1:
     v=np.array([[sum(j),len(j)] for j in days.values()])
     drawn=np.random.default_rng(seed).integers(len(days),size=(20000,len(days)))
     samples=v[drawn].sum(axis=1)
     lo,hi=np.quantile(samples[:,0]/samples[:,1],[.025,.975])
    agg.append(dict(区间=g,成本=cost,类型=kind,首次收回=step,信号=len(z),触发=len(hit),日期数=len(days),改善=sum(x>0 for x in gain),原盈变亏=sum(float(i['原净'])>0 and float(i['同手数新净'])<0 for i in hit),原合计=total(hit,'原净'),新合计=total(hit,'同手数新净'),变化=total(hit,'同手数改善'),每笔按5变化=sum(gain),触发均值=sum(gain)/len(hit) if hit else None,低端=lo,高端=hi,去掉最佳后=sum(gain)-max(gain) if gain else None,全信号均值=sum(gain)/len(z) if z else None))
output('同手数汇总',agg)
acct=fetch('账户核对');monthly=fetch('月末权益');deals=fetch('所有交易')
base={(i['g'],i['n']):i for i in acct if i['g']!='month'}
def amt(n,g='carry',k='eq'):return float(base[g,n][k])
res=[]
for name in ['A','B','U','M','S','D','G']:
 for suf in ('','2'):
  n=name+suf
  c=base['carry',n];p=[r for r in deals if r['n']==n and r['g']=='carry']
  e=[r for r in p if r['s']=='ETHUSDT' and r['type']=='fast' and r['d']=='-1']
  q=[r for r in monthly if r['方案']==n];r0=[r for r in acct if r['g']=='month' and r['n']==n]
  assert len(q)==len(r0)==23 and len(p)==sum(int(r['开单']) for r in q)==int(c['count'])
  assert abs(total(p,'net')+100-float(c['eq']))<1e-6
  res.append(dict(代码=n,期末=float(c['eq']),净利=float(c['net']),最低权益=float(c['low']),回撤=float(c['dd']),交易=len(p),盈利=int(c['win']),净胜率=100*int(c['win'])/len(p),月均=len(p)/23,最高月单=max(int(r['开单']) for r in q),盈利月=sum(float(r['变动'])>0 for r in q),最差重置期末=min(float(r['eq']) for r in r0),笔均净=total(p,'net')/len(p),持仓时间占比=100*float(c['held'])/int(c['samples']),双仓时间占比=100*float(c['dual'])/int(c['samples']),毛利=total(p,'gross'),手续费=total(p,'fee'),滑点=total(p,'slip'),资金费=total(p,'fund'),快速笔数=len(e),快速毛额=total(e,'gross'),快速净额=total(e,'net'),快速等额=total(e,'fixed'),返现期末=float(c['reb']),返现胜率=sum(float(i['net'])+.65*float(i['fee'])>0 for i in p)/len(p)*100,旧23=amt(n,'y23'),旧24=amt(n,'y24'),近期=amt(n,'recent')))
output('版本对照',res)
summary={i['代码']:i for i in res}
if __name__=='__main__':
 for i in agg:
  if i['区间']=='全部' and i['类型']=='快速' and i['首次收回'] in ('5','稍晚','任意'):print(i)
 print(summary['U'])
 print('PASS summary',len(res),len(agg))
