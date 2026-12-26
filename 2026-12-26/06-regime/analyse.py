from common import *
import collections as co,statistics as st
from datetime import datetime as dt,timedelta as td
names={'A':'原版','L':'等待改善','W':'固定市价确认','PW':'固定限价确认','T':'按单币趋势切换','I':'反向切换对照','C':'按双币趋势切换','B':'确认突破才挂单','D':'切换并排除逆势','Z':'只做均价回归','TZ':'单币切换加均价回归','PZ':'固定限价加均价回归'}
groups={'joined':'原研究段','oos':'新增两月','full':'全期连续'}
modes={'base':'基准','double':'双倍成本','noBTC':'禁开BTC空','late':'晚两分钟','strict':'穿价5基点','clip':'约束止损估价'}
def num(r,k='net'):return float(r[k])
def fl(v):return float(v) if v!='' else None
def fields(r,k):return [fl(r[a]) for a in k.split()]
def total(a,k='net'):return sum(num(r,k) for r in a)
def eq(x,y,tol=.00002):assert abs(float(x)-float(y))<tol,(x,y)
def q(g,n,mode='base',per='all'):return S['_'.join([g,per,n,mode])]
def decomp(a):return [len(a),sum(num(i)>0 for i in a),total(a),total(a,'gross'),total(a,'fee'),total(a,'slip'),total(a,'fund')]
def daysBelow(seq):
 longest=run=0;first=end=None
 for day,val in seq:
  if val<100-1e-8:
   if not run:start=day
   run+=1
   if run>longest:longest=run;first=start;end=day
  else:run=0
 return [sum(v<100-1e-8 for t,v in seq),longest,first,end]
def asPct(a):return sum(num(r)>0 for r in a)*100/len(a) if a else None
S={};B=co.defaultdict(list);D={};pending=co.defaultdict(list)
summary=[];allrows=[];parts=[];pairs=[];changes=[];months=[];reset=[];gates=[];windows=[];compar=[];risk=[];orders=[];tot=nt=0
for g,desc in groups.items():
 dates=json.loads(Path('out/'+g+'-daily.json').read_bytes())
 for a in rd('out/'+g+'-orders.csv'):B[a['key']].append(a)
 for a in rd('out/'+g+'-limits.csv'):pending[a['key']].append(a)
 for z in rd('out/'+g+'-stats.csv'):
  k,n,per,mode=[z[r] for r in ('key','n','period','mode')]
  assert k not in S and n in names and mode in modes
  S[k]=z;a=B[k];tot+=len(a)
  assert len(a)==int(z['trades']) and sum(num(t)>0 for t in a)==int(z['w'])
  if a:eq(z['wr'],asPct(a))
  else:assert z['wr']==''
  for key,col in [('net','net'),('fees','fee'),('gross','gross'),('slip','slip'),('fund','fund')]:eq(z[key],total(a,col))
  eq(z['net'],num(z,'cash')-100)
  for v in [60,65]:eq(z['reb'+str(v)],num(z,'cash')+.01*v*num(z,'fees'))
  busy={};uniq=set()
  for t in sorted(a,key=lambda v:int(v['in'])):
   busy={s:e for s,e in busy.items() if e>int(t['in'])}
   s=t['s'];d=int(t['d']);kind=t['type'];nt+=int(t['reason']=='TP')
   assert s in ('BTCUSDT','ETHUSDT') and s not in busy and len(busy)<2
   busy[s]=int(t['out'])
   assert z['start']<=t['setup']<=t['origin']<=t['signal']<t['opened']<=t['closed']<=z['end']
   assert (s,t['signal']) not in uniq;uniq.add((s,t['signal']))
   assert num(t,'margin')<=num(t,'equity')*.05+1e-7
   eq(num(t,'N'),num(t,'margin')*100);eq(t['goal'],max(4,num(t,'margin')*.8))
   eq(num(t),num(t,'gross')-num(t,'fee')-num(t,'slip')+num(t,'fund'))
   eq(num(t),num(t,'q')*(num(t,'exit')-num(t,'entry'))-num(t,'fee')+num(t,'fund'),.0002)
   if t['reason']=='TP':assert num(t)>=num(t,'goal')-1e-7
   if mode=='noBTC':assert not(s=='BTCUSDT' and d==-1)
   if kind=='range':assert n in ('Z','TZ','PZ') and num(t,'er')<.30000001 and num(t,'sigma')>0
   if kind=='wait':assert s=='BTCUSDT' and d==-1 and t['maker']=='0'
   trend=num(t,'er')>=.30 and d==int(t['dir']);agree=num(t,'peerER')>=.30 and d==int(t['peerDir'])
   assert bool(int(t['maker']))==(kind not in ('wait','range') and (n in ('PW','PZ') or n in ('T','D','TZ') and trend or n=='C' and trend and agree or n=='I' and not trend or n=='B' and kind=='breakout'))
   if per=='all' and mode=='base' and n in ('T','C','TZ','PW','W','B'):
    orders.append([desc,n,s,'多' if d==1 else '空',kind,t['signal'],t['opened'],t['closed'],t['reason'],t['regime'],'限价' if int(t['maker']) else '市价']+fields(t,'er dir peerER peerDir equity margin N entry exit stop take goal gross fee slip fund net mid sigma'))
  assert num(z,'minHead')>0 and num(z,'maker')==sum(int(t['maker']) for t in a)
  allrows.append([k,desc,n,names[n],per,modes[mode]]+fields(z,'trades w wr net cash dd low avg gross fees slip fund reb60 reb65 held streak same tp minTP requests maker bN bNet zN zNet outOfTape minHead rejectGoal rejectRoom considered'))
  if per!='all':
   reset.append([per,n,names[n],modes[mode]]+fields(z,'trades w wr net cash dd low held tp minTP maker zN zNet'));continue
  eq(sum(dates[k].values()),z['net'])
  assert len(pending[k])==int(z['requests'])
  expected={(t['s'],t['signal']):t for t in a if t['maker']=='1'}
  for t in pending[k]:
   assert t['signal']<t['from']<=t['to']
   if t['fill']:
    v=expected.pop((t['s'],t['signal']))
    assert v['opened']==t['to']==t['fill'];eq(v['entry'],t['limit'])
  assert not expected
  eqty=100;seq=[];bydate=co.defaultdict(list)
  for day,change in sorted(dates[k].items()):
   eqty+=change;seq.append((day,eqty));bydate[day[:7]].append(change)
  eq(eqty,z['cash']);D[k]=seq
  if mode!='base':continue
  bal=100
  for month,sums in bydate.items():
   new=bal+sum(sums)
   months.append([desc,n,month,sum(t['opened'].startswith(month) for t in a),bal,sum(sums),new]);bal=new
  risk.append([desc,n,len(seq),*daysBelow(seq),total(sorted(a,key=num,reverse=True)[:5]),total(sorted(a,key=num,reverse=True)[5:]),max(map(sum,bydate.values())),min(map(sum,bydate.values()))])
  for met,fn in [('币种方向',lambda t:t['s'][:3]+('多' if t['d']=='1' else '空')),('环境',lambda t:t['regime']),('类型',lambda t:t['type']),('执行',lambda t:'限价' if t['maker']=='1' else '市价'),('普通单环境',lambda t:'特殊' if t['type'] in ['wait','range'] else t['regime'])]:
   by=co.defaultdict(list)
   for t in a:by[fn(t)].append(t)
   for title,b in sorted(by.items()):parts.append([desc,n,met,title,*decomp(b),asPct(b),sum(i['reason']=='SL' for i in b)])
 for n in names:
  z=q(g,n)
  summary.append([desc,n,names[n]]+fields(z,'trades w wr net cash dd low avg held fees slip fund tp minTP maker requests zN zNet bN bNet reb60 reb65')+[num(q(g,n,mode),'cash') for mode in ('double','late','strict','noBTC','clip')])
 for X,Y in [('W','T'),('PW','T'),('T','I'),('W','C'),('PW','C'),('T','C'),('T','B'),('T','TZ'),('PW','PZ'),('T','D')]:
  def index(m):
   a=B[q(g,m)['key']];z={(i['s'],i['d'],i['origin'],i['type']):i for i in a};assert len(z)==len(a);return z
  a,b=index(X),index(Y)
  removed=sorted(a.keys()-b.keys());added=sorted(b.keys()-a.keys());same=sorted(a.keys()&b.keys())
  r=total([a[k] for k in removed]);u=total([b[k] for k in added]);v=sum(num(b[k])-num(a[k]) for k in same)
  net=num(q(g,Y))-num(q(g,X));eq(net,u-r+v)
  changes.append([desc,X,Y,len(removed),r,len(added),u,len(same),v,net])
  for key in sorted(a.keys()|b.keys(),key=lambda t:(t[2],t[0],t[1],t[3])):
   x,y=a.get(key,{}),b.get(key,{})
   pairs.append([desc,X,Y,*key,'移除' if not y else '新增' if not x else '共同']+[z.get(c,'') for z in (x,y) for c in ('maker','opened','closed','reason','net')])
for n in names:
 for mode in ('base','double'):
  a=[z for z in S.values() if z['n']==n and z['mode']==mode and z['period']!='all']
  assert len(a)==len({z['period'] for z in a})==21
  gates.append([n,names[n],modes[mode],len(a),sum(num(z)>0 for z in a),sum(num(z,'trades')>=40 for z in a),sum(float(z['wr'] or 0)>=75 for z in a),sum(num(z,'trades')>=40 and float(z['wr'] or 0)>=75 for z in a),min(int(z['trades']) for z in a),max(int(z['trades']) for z in a),st.median(num(z) for z in a),min(num(z) for z in a),max(num(z) for z in a)])
assert len(S)==720 and nt>0
table('全组结果','索引 区间 编号 方案 周期 条件 笔数 净胜 净胜率百分比 净利 期末 最大回撤百分比 最低权益 单均 价格毛利 手续费 滑点 资金费 返60期末 返65期末 持仓时间百分比 连亏 同向仓 主动止盈 最低主动止盈 委托信号 挂单成交 BTC空 BTC空净利 震荡单 震荡单净利 止损估价越界 最低维保余量 净利门槛未过 空间未过 震荡候选',allrows)
table('方案总览','区间 编号 方案 开仓 净胜 胜率百分比 净利 期末 回撤百分比 最低权益 单均 持仓时间百分比 交易费 滑点 资金费 止盈 最低止盈 限价成交 实挂信号 震荡成交 震荡净利 BTC空单 BTC空净利 返60期末 返65期末 双倍成本期末 延迟期末 穿价5基点期末 无BTC空期末 修正估价期末',summary)
table('重启月份','月份 编号 方案 条件 开单 净胜 胜率百分比 净利 期末 回撤百分比 最低权益 持仓百分比 止盈 最低止盈 限价 震荡成交 震荡净利',sorted(reset))
table('完整月达标','编号 方案 条件 月数 盈利月 满40单 胜率达标 两项同达 最少单 最多单 净利中位 最差月 最好月',gates)
table('账户逐月','区间 编号 月份 开单 初始权益 权益变化 月末权益',months)
table('回本与利润集中','区间 编号 日末数 低于本金日末数 最长连续低于本金 开始 结束 前五笔合计 其余合计 月变动最大 月变动最小',risk)
table('开仓分解','区间 编号 分类 子项 笔数 净胜 净利 毛利 手续费 滑点 资金费 净胜率百分比 硬止损',parts)
table('逐笔复盘','区间 编号 品种 方向 类型 信号 开仓分钟 平仓分钟 原因 环境 执行 ER 方向24 另币ER 另币方向24 权益 保证金 名义价值 入场 出场 止损 目标 止盈净利底线 毛利 手续费 滑点 资金费 净利 均价 波动',orders)
table('信号配对','区间 旧版 新版 币种 方向 原始时刻 类型 关系 旧限价 旧入 旧出 旧原因 旧净利 新限价 新入 新出 新原因 新净利',pairs)
table('变化拆解','区间 旧版 新版 移除数 移除净利 新增数 新增净利 共同数 共同净利变化 总差额',changes)
print('PASS account checks',len(S),'cases',tot,'closes',nt,'tp')
for row in gates:
 if row[2]=='基准':print(*row)
