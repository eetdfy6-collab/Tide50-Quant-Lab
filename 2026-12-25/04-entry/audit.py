import os,csv,json,hashlib,io,math,statistics as st,collections as c,sys,random,datetime as dt
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
if not __debug__:raise ValueError("enable assertions")
def read(n):return list(csv.DictReader(Path(n+'.csv').read_text(encoding='utf-8-sig').splitlines()))
def key(l=30,p='full',i='A',fee=5,slip=6,lag=1):return f'{l}_{p}_{i}_{fee}_{slip}_{lag}'
def by(o):return {(t['signal'],t['asset'],t['side']):t for t in o}
def pnl(o):return sum(float(x['net']) for x in o)
def close(x,y,eps=2e-5):assert abs(float(x)-float(y))<eps,(x,y)
def sha(b):return hashlib.sha256(b).hexdigest()
def save(k,rows):
 out=io.StringIO();assert all(len(r)==len(rows[0]) for r in rows)
 csv.writer(out,lineterminator='\r\n').writerows(rows)
 b=('\ufeff'+out.getvalue()).encode('utf8')
 f=Path(k+'.csv')
 if '--save' in sys.argv and not f.exists():f.write_bytes(b)
 assert f.read_bytes()==b
 print('PASS',k,len(rows)-1,len(b),sha(b)[:14])
def fmt(x):return round(float(x),5) if x!='' else ''
def transform(tag,k):return k.replace('holdout',tag)
labels=dict(zip('ABCDEFGHIJ',['原放量突破','入场复核','失效退场','入场复核加失效退出','加首根突破与失效退出','双向分钟保护','等边界回测','首根突破加入场复核','仅加首根突破','首根突破加双币确认与入场复核']))
periods={'full':'6月1日到12月23日','six':'6–11月连续','early':'6–9月','later':'10月到12月23日','april':'4月','march':'3月','12':'12月至23日'}
s={};t=c.defaultdict(list);daily={}
for tag in ['hist','april','march']:
 for lev in [30,100]:
  for suffix in ['','-v2']:
   name=f'{tag}{lev}{suffix}'
   for r in read(name+'-stats'):
    k=transform(tag,r['key']);assert k not in s
    r['period']=transform(tag,r['period']);s[k]=r
   for r in read(name+'-trades'):t[transform(tag,r['key'])].append(r)
   for k,v in json.loads(Path(name+'-days.json').read_text(encoding='utf8')).items():daily[transform(tag,k)]=v
summ=[['时段','分支','策略','杠杆','单边费用bp','单边滑点bp','延迟分钟','起点北京时间','截至北京时间','信号数','平仓数','盈利数','胜率%','净损益U','期末权益U','60%返还期末U','65%返还期末U','最大回撤%','最低权益U','最长连亏','手续费U','滑点U','资金费U','价差毛额U','主动止盈数','最低主动止盈净额U','平均每笔U','持仓时间%','同时同向分钟数','风险中断']]
cuts=0
for k,r in s.items():
 a=t[k];lev=int(r['lev'])
 assert len(a)==int(r['n']) and len(by(a))==len(a)
 assert int(r['w'])==sum(float(o['net'])>0 for o in a)
 if a:close(float(r['wr']),100*int(r['w'])/len(a))
 streak=mx=tp=0
 live=[];targets=[]
 for z in a:
  assert z['entryTime']>z['signal']>=z['setup'] and z['entryTime']<=z['exitTime']
  q,fill,exitPx,before,amt,im,net=[float(z[x]) for x in ('qty','entry','exit','equityBefore','notional','margin','net')]
  close(amt,im*lev);close(amt,abs(q)*fill);assert q*float(z['side'])>0 and im<=before*.05+1e-6
  close(net,(exitPx-fill)*q-float(z['fees'])+float(z['funding']))
  close(net,float(z['gross'])-float(z['slip'])-float(z['fees'])+float(z['funding']))
  close(float(z['fees']),abs(q)*(fill+exitPx)*float(r['fee'])/10000)
  if z['why']=='TP':
   tp+=1;targets.append(net);assert net>=max(4,im*.8)-1e-7
  streak=streak+1 if net<0 else 0;mx=max(mx,streak)
  live.append((z['entryTime']+'00',1,z['asset']))
  live.append((z['exitTime']+('59' if z['entryTime']==z['exitTime'] else '00'),0,z['asset']))
 assert mx==int(r['streak']) and tp==int(r['tp'])
 if tp:close(min(targets),r['minTP'])
 active=set()
 for moment,order,sym in sorted(live):
  if order:assert sym not in active;active.add(sym)
  else:active.remove(sym)
  assert len(active)<=2
 assert not active
 for x,y in [('fees','fees'),('slip','slippage'),('funding','fund')]:close(r[y],sum(float(z[x]) for z in a))
 if r['stop']:assert r['net']=='';cuts+=1
 else:
  close(r['net'],pnl(a));close(r['net'],sum(daily[k].values()))
  close(r['balance'],pnl(a)+100);close(r['balance65'],pnl(a)+100+float(r['fees'])*.65)
 summ.append([periods.get(r['period'],r['period']+'月'),r['id'],labels[r['id']],*[r[p] for p in ['lev','fee','slip','lag','start','until','signalCount','n','w']],*[fmt(r[p]) for p in ['wr','net','balance','balance60','balance65','dd','low','streak','fees','slippage','fund','raw','tp','minTP','avg','exposure','minutesBoth']],r['stop']])
assert len(s)==1300
save('一千三百组试验',summ)
table=[['杠杆','规则','币种','方向','信号收盘','开仓时间','平仓时间','形态','成交入价','成交出价','初始保证金U','平仓原因','手续费U','滑点U','资金费U','净损益U']]
why={'SL':'初始止损','TP':'主动止盈','FAIL':'突破失效','MOVE':'移动保护','TURN':'小时转向','TIME':'12小时到期','END':'回放期末'}
for l in [30,100]:
 for i in labels:
  for a in t[key(l,'full',i)]:
   table.append([l,i,a['asset'],'做多' if a['side']=='1' else '做空',a['signal'],a['entryTime'],a['exitTime'],{'breakout':'二次确认','pullback':'首次回踩','fast':'首根放量','wait':'等反弹','retest':'回测边界'}[a['type']],fmt(a['entry']),fmt(a['exit']),fmt(a['margin']),why[a['why']],*[fmt(a[j]) for j in ['fees','slip','funding','net']]])
save('主时段逐笔',table)
pairs=[['杠杆','时段','规则','币种','方向','信号时间','原平仓原因','实验平仓原因','原净额','实验净额','差额','成交类别']]
for l in [30,100]:
 for p in ['full','march','april']:
  a=by(t[key(l,p)])
  for i in 'BCDHJ':
   b=by(t[key(l,p,i)])
   delta=0
   for j in sorted(a.keys()|b.keys()):
    x=a.get(j);y=b.get(j)
    dx=float(x['net']) if x else 0;dy=float(y['net']) if y else 0
    delta+=dy-dx
    pairs.append([l,periods[p],i,j[1],'多' if j[2]=='1' else '空',j[0],why[x['why']] if x else '',why[y['why']] if y else '',fmt(dx) if x else '',fmt(dy) if y else '',fmt(dy-dx),'共有' if x and y else ('新增' if y else '未开')])
   close(delta,float(s[key(l,p,i)]['net'])-float(s[key(l,p)]['net']))
save('同信号盈亏归因',pairs)
w=read('windows');assert len(w)==3820
agg=[['杠杆','策略','成本','完成数','盈利数','最差期末U','期末中位U','最好期末U','相对原版改善次数','同日差额中位U','相对最差差额U','返65%后中位U']]
W={}
for r in w:
 W[int(r['lev']),r['id'],int(r['fee']),r['lo']]=r
 if not r['breach']:close(100+float(r['net']),r['balance'])
assert len(W)==len(w)
for lev in (30,100):
 for i in 'ABHIJ':
  for fee in (5,10):
   g=[r for (l,j,f,_),r in W.items() if (l,j,f)==(lev,i,fee) and not r['breach']]
   v=[float(z['balance']) for z in g]
   d=[float(z['balance'])-float(W[lev,'A',fee,z['lo']]['balance']) for z in g if W[lev,'A',fee,z['lo']]['balance']]
   agg.append([lev,i,'正常' if fee==5 else '双倍',len(g),sum(x>100 for x in v),fmt(min(v)),fmt(st.median(v)),fmt(max(v)),sum(x>1e-6 for x in d),fmt(st.median(d)),fmt(min(d)),fmt(st.median(float(z['end65']) for z in g))])
save('十五天启动对照',agg)
print('PASS ledger',len(s),sum(len(x) for x in t.values()),'cut',cuts,'windows',len(w))
