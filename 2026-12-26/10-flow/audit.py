from common import *
from statistics import median,mean
from prior.audit.verify_pairs import read_rows,validate
from collections import Counter,defaultdict
import random,math
def f(z,k='net'):return float(z[k]) if z[k] else None
def cols(z,fields):return [f(z,k) for k in fields.split()]
def eq(x,y):assert abs(x-y)<1e-6,(x,y)
def total(a,k='net'):return math.fsum(f(r,k) for r in a)
def wins(a):return sum(f(r)>0 for r in a)
names={'EB':'原趋势','V':'原放量震荡','F':'主动成交顺向','A':'逆向成交且价格收回','G':'累计成交差背离','O':'持仓量下降','I':'持仓量上升','J':'逆向成交收回且减仓','S':'越界收回','SJ':'越界收回再加双确认','EJ':'趋势加双确认','T':'趋势仅顺向增仓','ES':'趋势加越界收回'}
groups={'early':'前段','test':'后段','pool':'前后连续','seven':'最近七笔时段','all':'连续含七笔','dev':'2025年','check':'2026年1至11月','new':'最近七笔时段','hold':'2024年12月'}
modes={'base':'标准','lag':'指标晚一格','late':'延迟至3分','double':'双倍成本','cheap':'单边1基点滑点'}
stats={};books=defaultdict(list);days={};tp=0;rows=[];details=[];coverage=[];curve={};gate=[];combo=[];control=[]
for group in ['history','hold']:
 days.update(read('out/'+group+'-days.json'))
 for row in rd('out/'+group+'-stats.csv'):
  assert row['key'] not in stats
  stats[row['key']]=row
 path=Path('out/'+group+'-orders.csv')
 for z in rd(path):books[z['key']].append(z)
 for k,a in read_rows(path).items():
  amount,num,coll,_,_,_=validate(k,a)
  eq(amount,f(stats[k],'balance'));eq(num,f(stats[k],'tp'));eq(coll,f(stats[k],'same'))
  tp+=num
  for v in a:
   assert v['equity']*.05-v['margin']<v['entry']*(.0001 if v['s']=='BTCUSDT' else .001)/100+1e-6
   eq(float(v['gross'])-v['fee']-float(v['slip'])+v['fund'],v['net'])
   if v['asof']:assert v['asof']<=cn(int(v['signal']))[:16]
def get(n,p='1H',g='pool',m='base'):return stats['_'.join([p,g,n,m])]
def book(*args):return books[get(*args)['key']]
for k,x in stats.items():
 p,g,n,m=k.split('_');a=books[k]
 assert int(x['count'])==len(a) and wins(a)==int(x['w'])
 eq(total(a),f(x));eq(f(x),f(x,'rangeNet')+f(x,'oldNet'));eq(f(x,'reb65'),100+f(x)+.65*f(x,'fee'))
 if a:eq(f(x,'wr'),100*wins(a)/len(a))
 else:assert x['wr']==''
 rows.append([p,groups[g],n,names[n],modes[m],x['start'],x['end'],*cols(x,'count w wr net balance dd low avg held gross fee slip fund reb65 same range rangeNet old oldNet tp minTP offTape')])
 if m=='base':
  v=[100]
  for date,value in sorted(days[k].items()):v.append(v[-1]+value)
  eq(v[-1],f(x,'balance'));curve[k]=[round(q,4) for q in v]
  for z in a:
   details.append([p,groups[g],n,z['s'][:3],'多' if z['d']=='1' else '空',z['opened'],z['closed'],z['reason'],z['type'],z['asof'],*cols(z,'delta cvd chg sweep equity margin N entry exit goal gross fee slip fund net')])
for v in rd('out/coverage.csv'):
 coverage.append([v['p'],v['s'][:3],v['start'],v['stop'],int(v['count']),v['oiFirst'],*[int(v[r]) if v['status']=='ok' else None for r in ['exact','bad','crossOi','oiDiff']],f(v,'maxPct'),f(v,'oiMaxPct'),'排除日线' if v['status']!='ok' else '仅诊断' if v['p']=='4H' else '检查后使用'])
# Verify J signals by timestamp and identify their sensitivity to nearby OI snapshots.
a=rd('out/features.csv')
signals={(z['p'],z['lag'],z['s'],z['t']):z for z in a};assert len(signals)==len(a)
for z in a:
 assert int(z['end'])<=int(z['t']);eq(f(z,'delta'),f(z,'buy')-f(z,'sell'))
for k,x in stats.items():
 for z in books[k]:
  if x['p']=='price' or z['type']!='range':continue
  r=signals[x['p'],str(int(x['m']=='lag')),z['s'],z['signal']]
  eq(f(z,'chg'),f(r,'chg'));eq(f(z,'delta'),f(r,'delta'))
  if x['n'] in ['EJ','J','SJ']:assert r['J']==r['ok']=='1'
  if x['n'] in ['ES','S','SJ']:assert r['S']=='1'
for n in ['EB','V','J','EJ','S','T','SJ']:
 for g in ['early','test','pool','seven']:
  z=get(n,'1H',g)
  gate.append([n,groups[g],*cols(z,'count w wr net dd rangeNet'),f(z,'reb65')-100,*[f(get(n,'1H',g,m)) for m in ['double','late','lag','cheap']]])
for n in ['EB','V','J','EJ','EV']:
 windows=[q for q in rd('out/rolling.csv') if q['n']==n]
 combo.append([n,len(windows),wins(windows),sum(f(x)<0 for x in windows),median(f(x) for x in windows),min(f(x) for x in windows),max(f(x) for x in windows),max(int(x['count']) for x in windows),sum(f(x,'reb65')>0 for x in windows)])
# One signal, one account, same month/symbol/direction. Excludes unfinished trades at window end.
eligible=[v for v in rd('out/single.csv') if v['ok']=='1'];pool=defaultdict(list)
tag=lambda v:(v['time'][:7],v['s'],v['d'])
for v in eligible:pool[tag(v)].append(f(v,'bp'))
rng=random.Random(20261226)
for n in ['F','A','G','O','I','J','S','SJ']:
 chosen=[v for v in eligible if v[n]=='1'];ct=Counter(map(tag,chosen));q=len(chosen)
 if not q:continue
 bp=total(chosen,'bp')/q
 runs=sorted(sum(sum(rng.sample(pool[b],m)) for b,m in ct.items())/q for _ in range(5000))
 control.append([n,q,wins(chosen),bp,median(runs),runs[125],runs[4874],sum(v>=bp for v in runs)])
seven=[]
for x in sorted(book('V','5m','seven'),key=lambda v:v['in']):
 r=signals['5m','0',x['s'],x['signal']];d=int(x['d'])
 seven.append([x['opened'],x['s'][:3],'多' if d>0 else '空',f(x),*cols(x,'delta cvd chg'),int(d*f(x,'delta')>0),int(x['sweep']),int(r['J']),x['reason']])
assert len(seven)==7 and not any(x[8] for x in seven)
for z in rd('out/costs.csv'):
 if z['which']!='normal' or z['g']=='nov' or z['n']=='EV' or z['slip'] not in ('6','1'):continue
 x=get(z['n'],'1H',z['g'],'base' if z['slip']=='6' else 'cheap');eq(f(z),f(x));eq(f(z,'dd'),f(x,'dd'))
decision=[]
for g in ['early','test']:
 j=get('J','1H',g);e=get('EJ','1H',g);b=get('EB','1H',g)
 decision.append([groups[g],f(j),f(get('J','1H',g,'double')),f(e)-f(b),f(e,'dd')-f(b,'dd'),int(f(j)>0 and f(get('J','1H',g,'double'))>0 and f(e)>f(b) and f(e,'dd')<=f(b,'dd'))])
assert not all(r[-1] for r in decision)
table('切换检查','区间 双确认净利 双倍成本净利 组合比原趋势多赚 回撤增加百分点 通过',decision)
table('全部回测','周期 分段 版本 规则 情景 开始 结束 笔数 净胜 胜率百分比 净利 期末 最大回撤百分比 最低权益 单均 持仓百分比 毛利 手续费 滑点 资金费 返65期末 同向次数 震荡笔数 震荡净利 趋势笔数 趋势净利 主动止盈 最低止盈 止损估价越界',rows)
table('逐笔明细','周期 分段 版本 币种 方向 开仓 平仓 原因 类型 数据截至 净主动张数 三区间累计张数 持仓量变化百分比 越界 权益 保证金 名义价值 开价 平价 净利底线 毛利 手续费 滑点 资金费 净利',details)
table('主检验','版本 时段 笔数 净胜 胜率百分比 净利 回撤百分比 震荡净利 返65净利 双倍净利 延迟净利 指标滞后净利 低滑点净利',gate)
table('数据覆盖','周期 币种 主动量起点 截止 完整条数 持仓量起点 量精确一致 量差超千分之一 可对比持仓条数 持仓值不一致 最大量差百分比 最大持仓差百分比 处理',coverage)
table('首月重启','版本 窗口数 盈利 亏损 净利中位 最差净利 最好净利 最高笔数 返65盈利窗口',combo)
table('同量对照','版本 候选数 正收益笔数 实际净基点 随机中位 随机下界 随机上界 随机不差次数',control)
table('最近七笔','时间 币种 方向 净利 净主动张数 三格累计张数 持仓变化百分比 主动同向 越界 双确认 平仓原因',seven)
table('费用补充','区间 版本 单边滑点BP 条件 笔数 净胜 净利 回撤百分比 返65净利 震荡笔数 震荡净利',[[z['g'],z['n'],z['slip'],z['which'],*cols(z,'count w net dd reb65 range rangeNet')] for z in rd('out/costs.csv')])
print('PASS accounts',len(stats),sum(len(q) for q in books.values()),'TP',tp,'standard rows',len(details),'features',len(a),'controls',len(control)*5000)
