from common import *
import csv,io,json,collections as co,statistics as st,math
names=dict(zip('A L LV G W P PW PJ PV PR F E FE PF PE PFE'.split(),['模拟原版','等待标记价改善','等待并加缩量二试','核对含费入场价','等待加一分钟确认','普通限价','限价加一分钟确认','限价延至14分钟','限价加市价震荡单','波段和震荡都限价','等待去快速突破','等待去ETH空','等待去快突破及ETH空','限价去快速突破','限价去ETH空','限价去快突破及ETH空']))
groups={'joined':'全期连续','hold':'新取5至6月','fresh':'已知7至8月','isolated':'已知9至10月','continuous':'原长段'}
modes={'base':'基准','double':'双倍成本','strict':'穿过5基点','touch':'触价即成交','late':'延迟3分钟','equal':'挂单费5基点','noBTC':'去掉BTC空'}
def rd(n):
 with open(n,'r',encoding='utf-8-sig',newline='') as stream:return list(csv.DictReader(stream))
def csvout(n,cols,rows):
 b=io.StringIO(newline='');w=csv.writer(b);w.writerow(cols.split())
 for row in rows:assert len(cols.split())==len(row),(n,row);w.writerow([round(i,7) if isinstance(i,float) else i for i in row])
 put('reports/'+n+'.csv',b.getvalue().encode('utf-8-sig'))
def asnum(s):return None if s=='' else float(s)
def num(a,k='net'):return float(a[k])
def suma(a,k='net'):return sum(num(r,k) for r in a)
def fields(a,keys):return [asnum(a[k]) for k in keys.split()]
def close(a,b,tol=.00002):assert abs(float(a)-float(b))<tol,(a,b)
def agg(a):return len(a),sum(num(r)>0 for r in a),suma(a)
def mget(g,n,mode='base',period='all'):return S['_'.join([g,period,n,mode])]
def balance(g,n,m='base'):
 v=S.get('_'.join([g,'all',n,m]))
 return num(v,'end') if v else None
S={};B=co.defaultdict(list);D={};limits=co.defaultdict(list)
scenario=[];core=[];periods=[];sub=[];months=[];gates=[];roll=[];delta=[];pair=[];paths=[];stops=[];focus=[];book=[];closes=[];tops=[]
for g,desc in groups.items():
 daily=json.loads(Path('out/'+g+'-daily.json').read_bytes())
 for r in rd('out/'+g+'-orders.csv'):B[r['key']].append(r)
 for r in rd('out/'+g+'-limits.csv'):limits[r['key']].append(r)
 for z in rd('out/'+g+'-stats.csv'):
  k=z['key'];n=z['n'];a=B[k];mode=z['mode'];per=z['period'];assert k not in S
  S[k]=z;ct,w,cash=agg(a)
  assert ct==int(z['trades']) and w==int(z['wins']) and n in names
  if ct:close(num(z,'wr'),w*100/ct)
  else:assert z['wr']==''
  close(cash,z['net']);close(cash+100,z['end'])
  for j,i in [('fees','fee'),('slip','slip'),('fund','fund'),('raw','raw')]:close(z[j],suma(a,i))
  for r in [60,65]:close(num(z,'end')+.01*r*num(z,'fees'),z['reb'+str(r)])
  assert int(z['filled'])==sum(int(i['maker']) for i in a) and int(z['filled'])+int(z['missed'])==int(z['requests'])
  op={};seen=set()
  for v in sorted(a,key=lambda i:int(i['in'])):
   op={s:t for s,t in op.items() if t>int(v['in'])}
   assert len(op)<2 and v['s'] not in op and v['s'] in ('BTCUSDT','ETHUSDT')
   op[v['s']]=int(v['out'])
   key=v['signal'],v['s']
   assert key not in seen;seen.add(key)
   assert z['lo']<=v['setup']<=v['origin']<=v['signal']<v['opened']<=v['closed']<=z['hi']
   assert int(v['d'])*(num(v,'entry')-num(v,'sl'))>0
   close(num(v,'N'),100*num(v,'margin'));close(num(v,'goal'),max(4,num(v,'margin')*.8))
   assert num(v,'margin')<=num(v,'before')*.05+.000001
   if v['reason']=='TP':assert num(v)>=num(v,'goal')-.000001
   if mode=='noBTC':assert not (v['s']=='BTCUSDT' and v['d']=='-1')
   close(num(v,'raw')-num(v,'fee')-num(v,'slip')+num(v,'fund'),num(v))
   close(num(v,'q')*(num(v,'exit')-num(v,'entry'))-num(v,'fee')+num(v,'fund'),num(v),.00015)
  scenario.append([k,desc,n,names[n],per,modes[mode]]+fields(z,'trades wins wr net end dd low mean exposed raw fees slip fund reb60 reb65 filled missed requests attempts tp minTP nsl sl15 fast ethShort btcShort same streak outOfTape minHead'))
  if per!='all':
   months.append([per,n,names[n],modes[mode]]+fields(z,'trades wins wr net end dd low tp minTP filled nsl'));continue
  close(sum(daily[k].values()),cash)
  D[k]=daily[k]
  q=limits[k];assert len(q)==int(z['requests']) and sum(int(t['tries']) for t in q)==int(z['attempts'])
  maker={(v['s'],v['signal']):v for v in a if v['maker']=='1'}
  for r in q:
   assert r['signal']<r['first']<=r['last']
   if r['fill']:
    v=maker.pop((r['s'],r['signal']))
    assert v['opened']==r['fill']==r['last'];close(v['entry'],r['limit'])
   if mode=='base' and n=='PW':
    book.append([desc,r['s'],'多' if r['d']=='1' else '空',r['kind'],r['signal'],r['first'],r['last'],r['tries'],r['limit'],r['fill'],r['bestPenBp']])
  assert not maker
  if mode!='base':continue
  bymo=co.defaultdict(list)
  for date,change in sorted(daily[k].items()):bymo[date[:7]].append(change)
  eq=100
  for mo,seq in bymo.items():
   change=sum(seq);periods.append([desc,n,mo,sum(r['opened'].startswith(mo) for r in a),eq,change,eq+change]);eq+=change
  close(eq,z['end'])
  core.append([desc,n,names[n]]+fields(z,'trades wins wr net end dd low mean exposed tp minTP fees slip fund reb60 reb65 filled requests nsl sl15'))
  best=sorted(a,key=num,reverse=True)[:5]
  tops.append([desc,n,len(a),cash,suma(best),cash-suma(best),sum(num(v)>0 for v in best),max(bymo,key=lambda m:sum(bymo[m])),max(map(sum,bymo.values()))])
  for label,fn in [('挂单',lambda v:v['maker']=='1'),('原市价',lambda v:v['maker']=='0'),('BTC空',lambda v:v['s']=='BTCUSDT' and v['d']=='-1'),('ETH空',lambda v:v['s']=='ETHUSDT' and v['d']=='-1'),('快速突破',lambda v:v['kind']=='fast'),('确认突破',lambda v:v['kind']=='breakout'),('回踩',lambda v:v['kind']=='retest')]:
   b=[i for i in a if fn(i)]
   sub.append([desc,n,label,*agg(b),suma(b,'raw'),suma(b,'fee'),suma(b,'slip'),suma(b,'fund'),sum(v['reason']=='SL' for v in b)])
  if n=='PW':
   for v in a:focus.append([desc,v['s'],'多' if v['d']=='1' else '空',v['kind'],v['signal'],v['opened'],v['closed'],'限价' if v['maker']=='1' else '市价',v['reason']]+fields(v,'before N margin entry sl tp exit goal raw fee slip fund net'))
 for n in names:
  z=mget(g,n)
  core[-len(names)+list(names).index(n)].extend([balance(g,n,m) for m in ['double','noBTC','late','equal','strict','touch']])
 for fromid,toid in [('L','P'),('L','W'),('W','PW'),('P','PW'),('L','PW'),('P','PJ'),('P','PV'),('PV','PR'),('L','F'),('L','E'),('L','FE')]:
  def idx(n):
   a=B[mget(g,n)['key']]
   b={(r['s'],r['d'],r['origin'],r['kind']):r for r in a};assert len(a)==len(b);return b
  a=idx(fromid);b=idx(toid);cut=sorted(a.keys()-b.keys());more=sorted(b.keys()-a.keys());same=sorted(a.keys()&b.keys())
  removed=suma([a[i] for i in cut]);added=suma([b[i] for i in more]);drift=sum(num(b[i])-num(a[i]) for i in same)
  diff=balance(g,toid)-balance(g,fromid);close(diff,added-removed+drift)
  delta.append([desc,fromid,toid,len(cut),removed,len(more),added,len(same),drift,diff])
  if (fromid,toid) in [('L','P'),('L','PW'),('P','PW')]:
   for j in sorted(a.keys()|b.keys(),key=lambda k:(k[2],k[0],k[1],k[3])):
    u,v=a.get(j,{}),b.get(j,{})
    pair.append([desc,fromid,toid,*j,'移除' if not v else '新增' if not u else '共同']+[r.get(col,'') for r in (u,v) for col in ('opened','closed','reason','net','paidBp')])
allwin=rd('out/joined-windows.csv')
for n in names:
 for m in ['base','double']:
  z=[r for r in S.values() if r['n']==n and r['period']!='all' and r['mode']==m]
  assert len(z)==19 and len(set(v['period'] for v in z))==19
  gates.append([n,names[n],modes[m],len(z),sum(num(v)>0 for v in z),sum(int(v['trades'])>=40 for v in z),sum(float(v['wr'] or 0)>=75 for v in z),sum(int(v['trades'])>=40 and float(v['wr'] or 0)>=75 for v in z),min(int(v['trades']) for v in z),max(int(v['trades']) for v in z),st.median(num(v) for v in z),min(num(v) for v in z),max(num(v) for v in z)])
 a=[v for v in allwin if v['n']==n];b=[v for v in allwin if v['n']=='L']
 assert len(a)==587 and [z['start'] for z in a]==[z['start'] for z in b]
 v=[num(z) for z in a];gap=[num(i)-num(j) for i,j in zip(a,b)]
 roll.append([n,names[n],len(a),sum(t>0 for t in v),sum(t<0 for t in v),sum(z['trades']=='0' for z in a),st.median(v),min(v),max(v),sum(t>.00001 for t in gap),sum(abs(t)<=.00001 for t in gap),sum(t<-.00001 for t in gap)])
thin=rd('out/thin.csv')
assert len(thin)==402
for mode in ('base','double'):
 for pc in (100,75,50):
  a=[r for r in thin if r['mode']==mode and int(r['retain'])==pc]
  assert len(a)==len(set(z['seed'] for z in a))==(1 if pc==100 else 100)
  if pc==100:
   for i in ('end','dd','low'):close(a[0][i],mget('joined','PW',mode)[i])
  ends=sorted(num(z,'end') for z in a);dd=sorted(num(z,'dd') for z in a)
  paths.append([modes[mode],pc,len(a),sum(v<100 for v in ends),min(ends),ends[math.ceil(.1*len(a))-1],st.median(ends),ends[math.ceil(.9*len(a))-1],max(ends),st.median(dd),max(dd),st.median(num(z,'limits') for z in a)])
assert len(S)==1048
csvout('全部情景','索引 区间 编号 方案 月份 成本说明 开单 净胜 胜率百分比 净利 期末 回撤百分比 最低权益 单均 持仓时间百分比 毛利 交易费 滑点 净资金费 返60期末 返65期末 限价成交 限价未成交 实挂信号 逐分钟挂单 止盈 最低止盈 硬止损 15分钟内硬止损 快速突破 ETH空 BTC空 同向重合 最长连亏 止损估价越界 最低维保余量',scenario)
csvout('方案对照','区间 编号 方案 开单 净胜 胜率百分比 净利 期末 回撤百分比 最低权益 单均 持仓时间百分比 主动止盈 最小止盈 手续费 滑点 净资金费 返60期末 返65期末 限价成交 实挂信号 硬止损 早期硬止损 双倍成本期末 去BTC空期末 延迟期末 同费率期末 深穿5基点期末 触价期末',core)
csvout('逐月重启','月份 编号 方案 情景 开仓 胜单 胜率百分比 净利 期末 回撤百分比 最低权益 主动止盈 最低止盈 限价成交 硬止损',sorted(months))
csvout('整月达标','编号 方案 情景 完整月 盈利月 达40单 达75胜率 两项同达 最少单 最多单 净利中位 最差月 最好月',gates)
csvout('连续账户','区间 编号 月份 开仓 期初 月权益变动 期末',periods)
csvout('15日启动','编号 方案 窗口 盈利 亏损 空仓 净利中位 最差 最好 跑赢L 持平L 跑输L',roll)
csvout('交易类型','区间 编号 交易分组 笔数 净胜 净利 价格毛利 手续费 滑点 净资金费 硬止损',sub)
csvout('变化拆解','区间 旧方案 新方案 移除数量 移除净利 新增数量 新增净利 共同数量 共同净利变化 组合净利变化',delta)
csvout('信号配对','区间 旧方案 新方案 币种 方向 信号 类型 变化 旧入 旧出 旧原因 旧净利 旧改善基点 新入 新出 新原因 新净利 新改善基点',pair)
csvout('利润集中度','区间 编号 总笔数 净利 前五笔合计 其余净利 前五盈利数 最好月 最好月权益变化',tops)
csvout('PW逐笔','区间 币种 方向 类型 信号 开仓分钟 平仓分钟 方式 原因 开仓前权益 合约仓位 保证金 入场价 原止损 目标价 离场价 主动止盈门槛 毛利 手续费 滑点 净资金费 净利',focus)
csvout('PW挂单','区间 币种 方向 类型 信号 首次挂单 最后挂单 尝试次数 限价 成交分钟 最大穿价基点',book)
csvout('PW漏单压力','成本 信号保留比例 情景数 亏损路径数 最低余额 下10分位 中位余额 上90分位 最高余额 回撤中位 最大回撤 限价成交中位',paths)
print('PASS audit',len(S),'scenarios',sum(map(len,B.values())),'trade rows',len(allwin),'windows',len(thin),'paths',sum(map(len,limits.values())),'limit signals')
for ar in (gates,roll):
 for v in ar:
  if v[0] in ['PW','L','P','W']:print(*v)
for v in paths:print(*v)
