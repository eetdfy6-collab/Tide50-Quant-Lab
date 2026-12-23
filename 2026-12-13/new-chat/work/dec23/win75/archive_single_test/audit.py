from pathlib import Path
import json,csv,datetime as dt,math,collections
p=Path(__file__).resolve().parent
d,extra=[json.loads((p/(z+'.json')).read_text(encoding='utf8')) for z in ['simulation','extra']]
D=86400000;lo=d['lo'];hi=d['hi'];S=d['results']+extra['results']
fmt=lambda t:dt.datetime.fromtimestamp(t/1000,dt.timezone(dt.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M')
assert hi-lo==65*D and fmt(lo+18*D)=='2026-11-01 00:00' and fmt(lo+48*D)=='2026-12-01 00:00'
assert d['pool']==extra['pool'] and len(S)==60
names={'P':'云端现行','F':'仅加 4 U 下限','E':'提前至首根突破','L':'两边量比 1.5','V':'24 小时振幅筛选','M':'提前移动止损','W':'额外回踩','R':'假突破收回','B':'顺势直接突破','T':'回调后再突破'}
side={'long':'多','short':'空'}
def csvout(f,header,rows):
 with (p/f).open('w',encoding='utf-8-sig',newline='') as fp:
  writer=csv.writer(fp);writer.writerow(header)
  for row in rows:
   assert len(row)==len(header)
   writer.writerow([round(x,8) if isinstance(x,float) else x for x in row])
def pct(a,n):return 100*a/n if n else None
def tally(tr):
 n=len(tr);win=sum(x['net']>0 for x in tr);met=sum(x['net']>=4 for x in tr);tp=[x['net'] for x in tr if x['why']=='止盈'];net=sum(x['net'] for x in tr)
 return [n,win,pct(win,n),met,pct(met,n),len(tp),min(tp,default=None),sum(x<4 for x in tp),net,net/n if n else None]
def span(tr,start,end):
 return [r for r in tr if start<=r['start']<end]
def safe(x):return '—' if x is None else f'{x:.2f}'
rows=[];dr=[];trades=[];main=[];normal={};sample=[];tpcounts=[]
common=['编号','规则','方向','成本倍数','延迟分钟']
standard=['开仓数','净赢数','净胜率%','净赚至少4U数','赚满4U占比%','主动止盈数','最低主动止盈U','低于4U主动止盈数','净盈亏U','每笔净额U']
for a in S:
 z=a['id'];k=a['k'];tr=a['trades'];label=[z,names[z],side[k],a['cost'],a['delay']]
 full=tally(tr);assert full[0]==a['closed'] and full[1]==a['w'] and abs(full[8]+50-a['eq'])<1e-7
 if z!='P':assert full[7]==0
 for t in tr:
  trades.append(label+[t['s'],fmt(t['start']),fmt(t['end']),t['entry'],t['exit'],t['why'],t['fee'],t['fund'],t['net'],100*t['net']/5,int(t['net']>0),int(t['net']>=4)])
 bins=[('前30天',lo,lo+30*D),('后35天',lo+30*D,hi),('11月',lo+18*D,lo+48*D)]+[('滚动30天',t,t+30*D) for t in range(lo,hi-30*D+1,D)]
 stats=[]
 for tag,t,u in bins:
  temp=tally(span(tr,t,u));stats.append(temp)
  dr.append(label+[tag,fmt(t),fmt(u)]+temp)
 nov=stats[2];freq=[q[0] for q in stats[3:]];assert len(freq)==36
 passed=z!='P' and full[2]>=75 and nov[0]>=40 and full[7]==0 and full[5]>0
 row=label+full+[a['dd']*100,a['ex']*100,nov[0],nov[2],nov[3],min(freq),max(freq),sum(n>=40 for n in freq),stats[0][2],stats[1][2],stats[0][8],stats[1][8],'通过' if passed else '未通过']
 rows.append(row)
 if a['cost']==1 and not a['delay']:
  normal[z,k]=row
  if z!='P':tpcounts.append(full[5])
  main.append(f"| {z} {names[z]} | {side[k]} | {nov[0]} | {min(freq)}～{max(freq)} | {full[1]}/{full[0]} | {full[2]:.2f}% | {full[3]} | {full[8]:+.2f} | {a['dd']:.2%} |")
  if z in ['F','V','R']:sample.append(f"| {z} {names[z]} | {side[k]} | {stats[0][1]}/{stats[0][0]} | {stats[0][8]:+.2f} | {stats[1][1]}/{stats[1][0]} | {stats[1][8]:+.2f} |")
assert not any(r[-1]=='通过' for r in rows)
csvout('三项门槛对照.csv',common+standard+['连续最大回撤%','持仓时间占比%','11月开仓','11月净胜率%','11月赚满4U数','30天最少开仓','30天最多开仓','达40单窗口数共36','前30天净胜率%','后35天净胜率%','前30天净额U','后35天净额U','基础筛选'],rows)
csvout('分期与滚动30天.csv',common+['分组','北京时间起点含','终点不含']+standard,dr)
csvout('逐笔复核.csv',common+['合约简称','开仓时间','平仓时间','入场价含滑点','离场价含滑点','平仓类型','双边手续费U','资金费净额U','净额U','保证金收益率%','净盈利','达4U'],trades)
novsignals=[x for x in d['pool'] if lo+18*D<=x['t']<lo+48*D]
assert all(not x['truncated'] for x in novsignals)
assert [(len(z),sum(t['best']>=4 for t in z)) for z in [[x for x in novsignals if x['side']==i] for i in [1,-1]]]==[(38,6),(89,37)]
csvout('11月信号诊断.csv',['北京时间','合约简称','信号方向','事后12小时内最大净额U','首次达到4U时间','是否达到4U'],[[fmt(x['t']),x['s'],'多' if x['side']==1 else '空',x['best'],fmt(x['at']) if x['at'] else '',int(x['best']>=4)] for x in novsignals])
template=(p/'report.template').read_text(encoding='utf8')
report=template.replace('@MAIN@','\n'.join(main)).replace('@SAMPLE@','\n'.join(sample))
(p/'波段三项门槛检验.md').write_text(report,encoding='utf8')
import re
for z in re.findall(r'\]\(([^)]+)\)',report):
 if not z.startswith('https://'):assert (p/z).is_file(),z
for f,n in [('三项门槛对照.csv',60),('分期与滚动30天.csv',2340),('11月信号诊断.csv',127),('逐笔复核.csv',len(trades))]:
 assert len(list(csv.reader((p/f).read_text(encoding='utf-8-sig').splitlines())))==n+1
print('checked rows',len(rows),len(dr),len(novsignals),len(trades),'minimum floor all verified')
