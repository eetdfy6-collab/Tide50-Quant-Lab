from pathlib import Path
import csv
p=Path(__file__).resolve().parent
import datetime as dt,json
cn=dt.timezone(dt.timedelta(hours=8))
ts=lambda day,h=0:int(dt.datetime(2026,12,day,h,tzinfo=cn).timestamp()*1000)
tm=lambda t:dt.datetime.fromtimestamp(t/1000,cn).strftime('%m-%d %H:%M')
stats=[]
for s in ['BTC','ETH','BNB','SOL','XRP']:
 raw=json.loads((p/(s+'-4h.json')).read_text(encoding='utf-8-sig'))['data'][::-1]
 r=[[int(a[0]),*map(float,a[1:5])] for a in raw if int(a[0])>=ts(1) and a[5]=='1']
 assert [a[0] for a in r]==list(range(ts(1),ts(23,8),14400000))
 t,_,_,low,_=min(r,key=lambda a:a[3]);op=r[0][1];last=r[-1][4]
 after=[a for a in r if a[0]>=ts(6)]
 top=max(after,key=lambda a:a[2]);low2=min([a for a in after if a[0]>top[0]],default=[None,None,None,None],key=lambda a:a[3])
 post=[a for a in r if a[0]>=ts(20,4)]
 stat=[s,op,low,tm(t),100*(low/op-1),last,100*(last/op-1),100*(last/low-1),top[2],tm(top[0]),low2[3],tm(low2[0]) if low2[0] else '',sum(a[4]>a[1] for a in after),sum(a[4]<a[1] for a in after),min(a[3] for a in post),max(a[2] for a in post)]
 stats.append(stat)


def save(f,h,rows):
 with (p/f).open('w',encoding='utf-8-sig',newline='') as fp:
  writer=csv.writer(fp);writer.writerow(h)
  for row in rows:
   assert len(row)==len(h)
   writer.writerow([round(x,8) if type(x)==float else x for x in row])
save('12月行情.csv',['合约简称','月初标记价','月内低点','低点4小时柱起始时间','月初至低点%','12月23日08时收盘','月初至截止%','从低点反弹%','6日起最高','高点柱起点','该柱之后最低','低点柱起点','6日起阳线数','6日起阴线数','20日04时起最低','20日04时起最高'],stats)
d=json.loads((p/'shared.json').read_text(encoding='utf8'))
lo=d['lo'];hi=d['hi'];D=86400000
names={'P':'12月23日云端规则','F':'加4U止盈下限','E':'提前至首根突破','L':'两边量比1.5','V':'24小时振幅筛选','M':'提前移动止损','W':'额外回踩','R':'假突破收回','B':'顺势直接突破','T':'回调后再突破'}
rows=[];month=[];trades=[];table=[]
for a in d['results']:
 tr=a['trades'];n=len(tr);net=a['eq']-a['capital'];win=sum(x['net']>0 for x in tr);tp=[x['net'] for x in tr if x['why']=='止盈']
 assert n==a['closed'] and win==a['w'] and abs(sum(x['net'] for x in tr)-net)<1e-7
 assert a['peak']<=5
 if a['id']!='P':assert all(x>=4 for x in tp)
 nov=sum(lo+18*D<=x['start']<lo+48*D for x in tr)
 f=[sum(t<=x['start']<t+30*D for x in tr) for t in range(lo,hi-30*D+1,D)]
 label=[a['id'],names[a['id']],a['capital'],a['cost'],a['delay']]
 ok=n>0 and win*4>=3*n and nov>=40 and bool(tp) and min(tp)>=4
 def split(x):
  out=[]
  for side in ('long','short'):
   v=[r for r in x if r['side']==side];out.extend([len(v),sum(t['net']>0 for t in v),sum(t['net'] for t in v)])
  return out
 pair=split(tr)
 rows.append(label+[nov,min(f),max(f),n,win,100*win/n,len(tp),min(tp,default=None),sum(x<4 for x in tp),sum(x['net']>=4 for x in tr),net,100*a['dd'],100*a['ex'],a['peak'],a['mixed']]+pair+['通过' if ok else '未通过'])
 for start,end in [(1,6),(6,18),(1,18)]:
  v=[t for t in tr if ts(start)<=t['start']<ts(end)]
  month.append(label+[tm(ts(start)),tm(ts(end))]+split(v))
 if a['cost']==1 and a['delay']==0:
  for v in tr:
   trades.append(label+[v['s'],'多' if v['side']=='long' else '空',tm(v['start']),tm(v['end']),v['net'],v['why'],v['fee'],v['fund']])
  if a['id'] in ['P','F','V','M']:
   table.append(f"| {names[a['id']]} | {a['capital']} | {nov} | {win}/{n} | {win/n:.2%} | {net:+.2f} | {a['dd']:.2%} |")
assert len(rows)==60 and not any(row[-1]=='通过' for row in rows)
h=['方案','说明','单账户初始本金U','成本倍数','延迟分钟']
sh=['多单','盈利多单','多头净额U','空单','盈利空单','空头净额U']
save('单账户回放.csv',h+['11月开仓','30天最少开仓','30天最多开仓','全期平仓数','净赢数','净胜率%','主动止盈笔数','最低主动止盈U','止盈不足4U笔数','净赚至少4U笔数','净盈亏U','最大回撤%','有持仓时间%','峰值同时持仓数','异币多空共存分钟']+sh+['三项考核'],rows)
save('分阶段多空贡献.csv',h+['开仓起始含','开仓结束不含']+sh,month)
save('单账户普通成本逐笔.csv',h+['币种','方向','开仓时间','平仓时间','净额U','退出原因','双边手续费U','净资金费U'],trades)
print(len(rows),len(month),len(trades))
print(*table,sep='\n')
