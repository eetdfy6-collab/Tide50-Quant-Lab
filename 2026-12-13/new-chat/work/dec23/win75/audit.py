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
trades=[]
common=['编号','规则','方向','成本倍数','延迟分钟']
for a in S:
 z=a['id'];k=a['k'];tr=a['trades'];label=[z,names[z],side[k],a['cost'],a['delay']]
 full=tally(tr);assert full[0]==a['closed'] and full[1]==a['w'] and abs(full[8]+50-a['eq'])<1e-7
 if z!='P':assert full[7]==0
 for t in tr:
  trades.append(label+[t['s'],fmt(t['start']),fmt(t['end']),t['entry'],t['exit'],t['why'],t['fee'],t['fund'],t['net'],100*t['net']/5,int(t['net']>0),int(t['net']>=4)])
def metrics(tr,begin,until,final=False):
 # Open counts use entry times. Exit statistics include settlement at the right edge only at the end of the study.
 opened=sum(begin<=x['start']<until for x in tr)
 closed=[x for x in tr if begin<=x['end']<until or (final and x['end']==until)]
 return [opened]+tally(closed)
def gate(m,monthly):
 # Check unrounded ratios, avoid credit for zero observations.
 rate=m[1]>0 and 4*m[2]>=3*m[1]
 freq=bool(monthly) and min(monthly)>=40
 floor=m[6]>0 and m[8]==0
 return [rate,freq,floor,rate and freq and floor]
def mark(x):return '通过' if x else '未通过'
assert gate([41,40,30,75,30,75,30,4,0],[40])==[True]*4
assert not gate([41,40,29,72.5,29,72.5,29,4,0],[40])[-1]
assert not gate([41,40,30,75,30,75,30,4,0],[39,50])[-1]
assert not gate([41,40,30,75,29,72.5,30,3.99,1],[40])[-1]
assert not gate([41,40,30,75,0,0,0,None,0],[40])[-1]
groups=collections.defaultdict(dict)
for a in S:
 key=(a['id'],a['cost'],a['delay'])
 assert a['k'] not in groups[key]
 groups[key][a['k']]=a
assert len(groups)==30
dr=[];summary=[];table=[];stress=[];details=[]
cols=['编号','规则','成本倍数','延迟分钟']
base=['合计开仓','合计平仓','净盈利笔数','合并净胜率%','净赚至少4U数','赚满4U占比%','主动止盈数','最低主动止盈U','低于4U主动止盈数','合并净盈亏U','平均每笔净额U']
for (z,cost,delay),books in sorted(groups.items(),key=lambda r:(r[0][1],r[0][2],list(names).index(r[0][0]))):
 assert set(books)=={'long','short'}
 a,b=books['long'],books['short']
 tr=a['trades']+b['trades']
 label=[z,names[z],cost,delay]
 full=metrics(tr,lo,hi,True)
 assert full[0]==full[1]==a['closed']+b['closed'] and full[2]==a['w']+b['w']
 assert abs(a['eq']+b['eq']-100-full[9])<1e-7
 windows=[('前30天',lo,lo+30*D),('后35天',lo+30*D,hi),('完整自然月11月',lo+18*D,lo+48*D)]+[('滚动30天',t,t+30*D) for t in range(lo,hi-30*D+1,D)]
 stats=[]
 for tag,t,u in windows:
  both=metrics(tr,t,u,u==hi);stats.append(both)
  count=[len(span(book['trades'],t,u)) for book in (a,b)]
  assert sum(count)==both[0]
  dr.append(label+[tag,fmt(t),fmt(u)]+count+both)
 assert all(stats[0][i]+stats[1][i]==full[i] for i in [0,1,2,4,6,8])
 nov=stats[2];freq=[q[0] for q in stats[3:]]
 check=gate(full,[nov[0]])
 count=[len(span(book['trades'],lo+18*D,lo+48*D)) for book in (a,b)]
 summary.append(label+full+count+nov[:4]+[min(freq),max(freq),sum(n>=40 for n in freq)]+list(map(mark,check)))
 details.extend([label+[side[h['k']],h['closed'],h['w'],pct(h['w'],h['closed']),h['eq']-50,h['dd']*100,h['ex']*100] for h in (a,b)])
 if cost==1 and delay==0:
  table.append(f"| {z} {names[z]} | {count[0]} + {count[1]} = {nov[0]} | {min(freq)}～{max(freq)} | {full[2]}/{full[1]} | {safe(full[3])}% | {full[6]} | {full[7]:.4f} | {full[9]:+.2f} | {mark(check[-1])} |")
 if z in ('P','F','V','M'):
  stress.append(f"| {z} {names[z]} | {cost} 倍 | {delay} 分钟 | {nov[0]} | {nov[2]}/{nov[1]} | {safe(nov[3])}% | {safe(full[3])}% | {full[9]:+.2f} |")
csvout('三项门槛对照.csv',cols+base+['11月多头开仓','11月空头开仓','11月合计开仓','11月合计平仓','11月净赢数','11月合并净胜率%','30天最少开仓','30天最多开仓','达40单窗口数共36','合并净胜率≥75%','11月两户合计≥40单','主动止盈每笔≥4U','三项同时满足'],summary)
csvout('分期与滚动30天.csv',cols+['分组','起点北京时间含','终点北京时间','多头开仓','空头开仓']+base,dr)
csvout('多空明细仅供诊断.csv',cols+['方向','平仓笔数','盈利笔数','净胜率%','净盈亏U','账户最大回撤%','持仓时间占比%'],details)
print('normal combined tests',len(table),'passed',sum(r[-1]=='通过' for r in summary[:10]))
csvout('逐笔复核.csv',common+['合约简称','开仓时间','平仓时间','入场价含滑点','离场价含滑点','平仓类型','双边手续费U','资金费净额U','净额U','保证金收益率%','净盈利','达4U'],trades)
novsignals=[x for x in d['pool'] if lo+18*D<=x['t']<lo+48*D]
assert all(not x['truncated'] for x in novsignals)
assert [(len(z),sum(t['best']>=4 for t in z)) for z in [[x for x in novsignals if x['side']==i] for i in [1,-1]]]==[(38,6),(89,37)]
csvout('11月信号诊断.csv',['北京时间','合约简称','信号方向','事后12小时内最大净额U','首次达到4U时间','是否达到4U'],[[fmt(x['t']),x['s'],'多' if x['side']==1 else '空',x['best'],fmt(x['at']) if x['at'] else '',int(x['best']>=4)] for x in novsignals])
template=(p/'report.template').read_text(encoding='utf8')
report=template.replace('@MAIN@','\n'.join(table)).replace('@SAMPLE@','\n'.join(stress))
(p/'波段三项门槛检验.md').write_text(report,encoding='utf8')
import re
for z in re.findall(r'\]\(([^)]+)\)',report):
 if not z.startswith('https://'):assert (p/z).is_file(),z
for f,n in [('三项门槛对照.csv',30),('分期与滚动30天.csv',1170),('11月信号诊断.csv',127),('逐笔复核.csv',len(trades))]:
 assert len(list(csv.reader((p/f).read_text(encoding='utf-8-sig').splitlines())))==n+1
print('checked rows',len(summary),len(dr),len(novsignals),len(trades),'minimum floor all verified')
