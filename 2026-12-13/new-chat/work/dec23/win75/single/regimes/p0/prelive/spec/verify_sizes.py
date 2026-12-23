"""Offline verification. No account, order, or network code."""
import csv,json,datetime as dt,sys
from pathlib import Path
from decimal import Decimal as D,getcontext,ROUND_FLOOR,ROUND_CEILING
from collections import Counter
from statistics import mean
getcontext().prec=40
folder=Path(__file__).resolve().parent
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'),parse_float=D)
def fmt(t):return dt.datetime.fromtimestamp(int(t)/1000,dt.timezone(dt.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S')
def text(d):
 if isinstance(d,D):return format(d.quantize(D('0.0000000001')),'f').rstrip('0').rstrip('.') or '0'
 return d
def write(name,rows):
 with (folder/name).open('w',encoding='utf-8-sig',newline='') as f:
  out=csv.DictWriter(f,fieldnames=list(rows[0]));out.writeheader()
  for r in rows:out.writerow({k:text(v) for k,v in r.items()})
def yn(v):return '是' if v else '否'
def align(x,step,up=False):return (x/step).to_integral_value(rounding=ROUND_CEILING if up else ROUND_FLOOR)*step
snap=load(folder/'okx_public.json');hist=load(folder.parent.parent/'history.json')
by={r['instId'].split('-')[0]:r for r in snap['instruments']['data']}
mark={r['instId'].split('-')[0]:r for r in snap['mark-price']['data']}
N=D('150');Lev=D(30);SL=D('.0006');F=D('.0005');profit=D('4')
assert set(by)==set(mark)==set(('BTC','ETH','SOL','BNB','XRP'))
def size(sym,px):
 r=by[sym];lot=D(r['lotSz']);unit=D(r['ctVal'])*D(r['ctMult']);raw=N/(px*unit)
 qty=align(raw,lot)
 actual=px*unit*qty
 assert actual<=N<actual+px*unit*lot
 fits=r['state']=='live' and D(r['minSz'])<=qty<=D(r['maxMktSz']) and qty%lot==0 and D(r['lever'])>=Lev
 return {'目标张数未取整':raw,'向下取整张数':qty,'对应币数':qty*unit,'取整名义额U':actual,'目标缺口U':N-actual,'缩减比例%':100*(N-actual)/N,'30倍初始保证金估算U':actual/Lev,'原150U精确可达':yn(fits and actual==N),'取整后公开张数规则合格':yn(fits)}
specs=[]
for sym in ('BTC','ETH','BNB','SOL','XRP'):
 r=by[sym];m=mark[sym]
 assert (r['instType'],r['ctType'],r['settleCcy'],r['ctValCcy'],r['ctMult'])==('SWAP','linear','USDT',sym,'1')
 assert m['instId']==r['instId']==sym+'-USDT-SWAP'
 assert abs(int(m['ts'])-snap['mark-price']['fetched'])<=30000
 raw={k:r[k] for k in ['instId','state','ctType','ctVal','ctValCcy','ctMult','minSz','lotSz','maxMktSz','tickSz','lever']}
 px=D(m['markPx'])
 specs.append({'规格抓取北京时间':fmt(snap['instruments']['fetched']),'标记价北京时间':fmt(m['ts']),**raw,'当时标记价':px,'最小张数对应名义额U':px*D(r['ctVal'])*D(r['minSz']),**size(sym,px)})
write('合约规格与快照示例.csv',specs)
source,=[r for r in hist['results'] if (r['id'],r['capital'],r['cost'],r['delay'])==('FXG',100,1,0)]
assert source['closed']==len(source['trades'])==114
details=[]
for i,tr in enumerate(source['trades'],1):
 sym=tr['s'][:-4];r=by[sym];tick=D(r['tickSz'])
 d=1 if tr['side']=='long' else -1;entry=D(tr['entry']);exit=D(tr['exit'])
 initial=size(sym,entry);n=initial['取整名义额U']
 assert initial['取整后公开张数规则合格']=='是'
 q=d*initial['对应币数'];factor=n/N
 fee=F*(n+abs(q)*exit);fund=tr['fund']*factor;net=q*(exit-entry)-fee+fund
 assert abs(fee-tr['fee']*factor)<D('1e-9') and abs(net-tr['net']*factor)<D('1e-9')
 rawmark=entry/(1+d*SL)
 def paid(notional):
  qt=notional*d/entry
  return (profit+qt*entry+notional*F)/((qt-abs(qt)*F)*(1-d*SL))
 def pct(x):return d*(x/rawmark-1)*100
 price=paid(n)
 rounded=align(price,tick,d>0)
 assert (rounded*(1-d*SL)*(q-abs(q)*F)-q*entry-n*F)>=profit-D('1e-20')
 tp=tr['why']=='止盈'
 details.append({'序号':i,'合约':r['instId'],'方向':'多' if d==1 else '空','入场北京时间':fmt(tr['start']),'退出北京时间':fmt(tr['end']),'历史模拟成交价含滑点':entry,'历史模拟退出价含滑点':exit,'每张合约币量':D(r['ctVal']),'最小张数':D(r['minSz']),'合约步长张':D(r['lotSz']),'最小价格步长':tick,**initial,'退出原因':tr['why'],'原净额U':tr['net'],'取整原时点双边费用U':fee,'取整原时点资金费净收支U':fund,'取整原时点净额U':net,'原止盈取整后净额仍达4U':yn(net>=4) if tp else '不适用','不计资金费原4U所需顺向幅度%':pct(paid(N)),'不计资金费取整后4U所需顺向幅度%':pct(price),'取整后4U且按价步保守折算所需幅度%':pct(rounded),'4U占实际保证金比例%':400*Lev/n})
write('FXG合约规格逐笔核对.csv',details)
assert abs(sum(r['原净额U'] for r in details)-source['eq']+100)<D('1e-8')
summary=[]
for s in ('BTC','ETH','BNB','SOL','XRP','总计'):
 tr=[r for r in details if s=='总计' or r['合约'].startswith(s+'-')]
 if not tr:continue
 tp=[r for r in tr if r['退出原因']=='止盈']
 ns=[r['取整名义额U'] for r in tr]
 summary.append({'币种':s,'回放笔数':len(tr),'取整合格笔数':sum(r['取整后公开张数规则合格']=='是' for r in tr),'精确150U笔数':sum(r['原150U精确可达']=='是' for r in tr),'取整最低名义额U':min(ns),'取整平均名义额U':mean(ns),'取整最高名义额U':max(ns),'平均初始保证金U':mean(ns)/Lev,'原主动止盈数':len(tp),'原止盈取整净额仍达4U':sum(r['取整原时点净额U']>=4 for r in tp),'原止盈取整净额最低U':min((r['取整原时点净额U']for r in tp),default=None),'原始净额U':sum(r['原净额U'] for r in tr),'原退出时点取整净额U':sum(r['取整原时点净额U']for r in tr)})
write('合约规格汇总.csv',summary)
for r in summary:print(*[text(a) for a in r.values()])
for r in specs:print(r['instId'],r['当时标记价'],r['向下取整张数'],r['取整名义额U'],r['30倍初始保证金估算U'])
print('止盈低于4',[(r['序号'],r['合约'],r['原净额U'],text(r['取整原时点净额U'])) for r in details if r['原止盈取整后净额仍达4U']=='否'])
for k in ('不计资金费原4U所需顺向幅度%','不计资金费取整后4U所需顺向幅度%','取整后4U且按价步保守折算所需幅度%','4U占实际保证金比例%'):
 print(k,*[text(f(r[k] for r in details)) for f in (min,max)])

