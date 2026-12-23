from pathlib import Path
import csv,datetime as dt,json,collections,math
p=Path(__file__).resolve().parent
def read(f):return json.loads((p/(f+'.json')).read_text(encoding='utf8'))
tz=dt.timezone(dt.timedelta(hours=8))
def tm(t):return dt.datetime.fromtimestamp(t/1000,tz).strftime('%Y-%m-%d %H:%M')
def write(f,header,rows):
 with (p/(f+'.csv')).open('w',encoding='utf-8-sig',newline='') as h:
  w=csv.writer(h); w.writerow(header)
  for row in rows:
   assert len(row)==len(header)
   w.writerow([round(n,8) if type(n)==float else n for n in row])
names={'FXG':'原始基线','D':'不追远','T':'等待通道回踩','H':'等待中点回踩','P':'前日高低点空间','W':'历史波动空间','K':'三重空间筛选','DH':'追远才等回踩','SH':'空间不足才等','KH':'任一风险就等'}
labels={'history':'历史59天','recent':'近期130小时','hold':'10月初13天'}
reg={'up':'上涨趋势','down':'下跌趋势','range':'宽幅震荡','quiet':'窄幅'}
def score(t):
 n=len(t);w=sum(x['net']>0 for x in t);pnl=sum(x['net'] for x in t)
 return [n,w,100*w/n if n else None,pnl,pnl/n if n else None]
head=['样本','方案','名称','本金U','成本倍数','延迟分钟']
metric=['平仓数','净赢数','净胜率%','净额U','每单净额U']
rows=[];ledger=[];parts=[];obj=[]
for window in labels:
 d=read(window);f=read('supp-'+window)
 lo,hi=d['lo'],d['hi']
 assert (lo,hi)==(f['lo'],f['hi'])
 if window!='hold':
  chk=read('../follow-'+window)['results']
  for a in d['results']:
   if a['id']=='FXG':
    b=next(z for z in chk if z['id']=='FXG' and all(a[k]==z[k] for k in ['cost','delay','capital']))
    assert a['eq']==b['eq'] and a['dd']==b['dd'] and len(a['trades'])==len(b['trades'])
    assert all(all(x[q]==y[q] for q in ['s','side','start','end','entry','exit','net','fee','fund','why','regime','adx','rate']) for x,y in zip(b['trades'],a['trades']))
 for a in d['results']+f['results']:
  k=a['id'];capital=a['capital'];cost=a['cost'];delay=a['delay'];tr=a['trades']
  h=[labels[window],k,names[k],capital,cost,delay]
  z=score(tr);tp=[x['net'] for x in tr if x['why']=='止盈']; full=window=='history'
  assert z[:2]==[a['closed'],a['w']] and abs(z[3]+capital-a['eq'])<1e-7
  assert all(i>=4 for i in tp)
  nov=sum(tm(r['start'])[:7]=='2026-11' for r in tr) if full else None
  days=collections.Counter();free=fees=slip=funding=0
  for t in tr:
   side=1 if t['side']=='long' else -1
   q=side*150/t['entry'];m=.0006*cost
   pi=t['entry']/(1+side*m);po=t['exit']/(1-side*m)
   gross=q*(po-pi);s=abs(q)*m*(pi+po)
   assert abs(gross-t['fee']-s+t['fund']-t['net'])<1e-7
   free+=gross;fees+=t['fee'];slip+=s;funding+=t['fund']
   day=tm(t['start'])[:10];days[day]+=t['net']
   ledger.append(h+[tm(t['start']),tm(t['end']),t['s'],'多' if side==1 else '空',reg[t['regime']],t['why'],gross,t['fee'],s,t['fund'],t['net'],t['net']/5*100,t['entry'],t['exit'],t['adx'],100*t['amp'],t['dir4h'],t['btc'],tm(t['origin']),t['kind'],t['vr'],t['distance'],100*t['space'],100*t['need'],t['hits'],100*t['rate']])
  assert abs(free-fees-slip+funding-z[3])<1e-7
  best=max(days,key=days.get) if days else None; excl=z[3]-days[best] if best else None
  passed=full and nov>=40 and bool(tp) and z[2]>=75
  rows.append(h+z+[nov,len(tp),min(tp,default=None),sum(x['net']>=4 for x in tr),a['dd']*100,a['ex']*100,a['peak'],free,fees,slip,funding,best,days[best],excl,'通过' if passed else '未通过' if full else '不足一个月'])
  breakdown={}
  groups={'方向':{'做多':lambda x:x['side']=='long','做空':lambda x:x['side']=='short'},'环境':{v:lambda x,c=c:x['regime']==c for c,v in reg.items()},'离场':{v:lambda x,c=v:x['why']==c for v in ['止损','止盈','移动止损','持仓超时','小时区间反向','期末模拟结算']},'品种':{v:lambda x,c=v:x['s']==c for v in ['BTCUSDT','ETHUSDT','BNBUSDT','SOLUSDT','XRPUSDT']}}
  if full:groups['分期']={'前30天':lambda x:x['start']<lo+30*86400000,'后29天':lambda x:x['start']>=lo+30*86400000}
  for by,items in groups.items():
   cnt=0
   for key,fn in items.items():
    t=score([x for x in tr if fn(x)]);cnt+=t[0]
    parts.append(h+[by,key]+t)
    if t[0] and by in ['方向','环境','离场','分期']:breakdown[key]=t
   assert cnt==z[0],(k,by,cnt,z)
  obj.append(dict(k=k,name=names[k],window=window,capital=capital,cost=cost,delay=delay,n=z[0],w=z[1],rate=z[2],pnl=z[3],nov=nov,tp=len(tp),low=min(tp,default=None),dd=100*a['dd'],ex=100*a['ex'],best=best,excl=excl,groups=breakdown))
assert len(rows)==180 and len(set(tuple(v[:6]) for v in rows))==180
assert not any(r[-1]=='通过' for r in rows)
write('回放总表',head+metric+['11月开仓','主动止盈数','最低主动止盈U','所有净赚满4U笔数','最大回撤%','持仓时间占比%','持仓峰值','毛盈亏U','手续费U','滑点U','资金费净额U','贡献最大开仓日','该日开仓净贡献U','扣除该日贡献后的净额U','门槛判定'],rows)
write('逐笔记录',head+['开仓北京时间','平仓北京时间','合约','方向','小时环境','离场','价格毛盈亏U','手续费U','滑点U','资金费净额U','净额U','保证金净收益%','模拟开仓价','模拟离场价','ADX14','24时振幅%','4h方向','BTC方向','原信号收盘','形态','原量比','确认距边界ATR倍数','距前日极值百分点负为越界','目标幅度%','历史覆盖段数','上次费率%'],ledger)
write('方向与环境',head+['分组','类别']+metric,parts)
(p/'metrics.json').write_text(json.dumps(obj,ensure_ascii=False),encoding='utf8')
print('baseline OK / cases / trades / subgroups',len(rows),len(ledger),len(parts))
for r in rows:
 if r[1] in ['P','DH'] and r[3:6]==[100,1,0]:print([round(x,3) if isinstance(x,float) else x for x in r])
