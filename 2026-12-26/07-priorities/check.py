from common import *
import collections as co,statistics as st
from datetime import datetime as dt,timedelta as td
S={};B=co.defaultdict(list);days={}
plan=json.loads(Path('out/decision.json').read_bytes());names=plan['variants'];winner=plan['chosen']
groups={'dev':'已知段','new':'新增两月','all':'完整连续'}
modes={'base':'基准','double':'双倍成本','clip':'约束止损成交价','late':'延迟三分钟','strict':'限价穿过5基点','noBTC':'禁BTC空'}
def get(g,n,m='base',per='all'):return S['_'.join((g,per,n,m))]
def tr(g,n,m='base',per='all'):return B[get(g,n,m,per)['key']]
def val(v):return None if v=='' else float(v)
def f(v,k='net'):return float(v[k])
def cols(v,keys):return [val(v[j]) for j in keys.split()]
def agg(a,k='net'):return sum(f(v,k) for v in a)
def eq(x,y,t=.00002):assert abs(float(x)-float(y))<t,(x,y)
def signs(a):return [len(a),sum(f(r)>0 for r in a),agg(a),agg(a,'fee'),agg(a,'slip'),agg(a,'fund')]
raw=[];summary=[];month=[];monthly=[];gate=[];parts=[];draw=[];steps=[];diff=[];less=[];history=[];signal=[];arm=[];alln=0;matches=0;held=0
for g,label in groups.items():
 for r in rd('out/'+g+'-orders.csv'):B[r['key']].append(r)
 D=json.loads(Path('out/'+g+'-daily.json').read_bytes())
 for z in rd('out/'+g+'-stats.csv'):
  k,n,mode,per=z['key'],z['n'],z['mode'],z['period']
  assert k not in S and n in names and mode in modes;S[k]=z
  a=B[k];alln+=len(a)
  assert f(z,'count')==len(a) and f(z,'w')==sum(f(r)>0 for r in a)
  assert f(z,'head')>0 and f(z,'low')<=min(100,f(z,'end'))+.00001
  if a:eq(z['wr'],100*int(z['w'])/len(a))
  else:assert z['wr']==''
  for j in ('net','fee','slip','gross','fund'):eq(z[j],agg(a,j))
  eq(100+agg(a),z['end'])
  for pc in (60,65):eq(f(z,'end')+f(z,'fee')*.01*pc,z['reb'+str(pc)])
  openpos={}
  for v in sorted(a,key=lambda r:int(r['in'])):
   s=v['s'];d=int(v['d']);ts=int(v['in']);te=int(v['out']);why=v['reason']
   openpos={p:t for p,t in openpos.items() if t>ts}
   assert len(openpos)<2 and s not in openpos and s in ('BTCUSDT','ETHUSDT');openpos[s]=te
   assert z['from']<=v['setup']<=v['origin']<=v['signal']<v['opened']<=v['closed']<=z['to']
   assert f(v,'margin')<=.05*f(v,'equity')+1e-7
   eq(f(v,'margin')*100,v['N']);eq(max(4,.8*f(v,'margin')),v['goal'])
   eq(f(v,'gross')-f(v,'fee')-f(v,'slip')+f(v,'fund'),v['net'])
   eq(f(v,'q')*(f(v,'exit')-f(v,'entry'))-f(v,'fee')+f(v,'fund'),v['net'],.0002)
   if why in ('LOCK','TP'):assert f(v)>=f(v,'goal')-1e-7
   if v['armed']:
    assert ts<int(v['armed'])<=te and f(v,'armNet')>=f(v,'goal')-1e-7
    eq(v['lock'],max(f(v,'goal'),.75*f(v,'peak')))
    if why in ('LOCK','UNDER'):assert f(v)<=f(v,'lock')+1e-7 and te>int(v['armed'])
   if d<0 and s=='ETHUSDT' and 'E' in n:
    assert n!='EX' and f(v,'peerER')>=.3-1e-7 and v['peerDir']=='-1'
   if d<0 and s=='BTCUSDT':
    assert mode!='noBTC'
    if 'B' in n and n!='BX':assert v['hit'] and int(v['hit'])<ts
   if why=='FAIL':assert 'S' in n and te%900000==0 and te-ts>=1800000 and int(v['backs'])>=2 and f(v)<=0
  for j,cond in [('tp',lambda v:v['reason'] in ['LOCK','TP']),('armed',lambda v:v['armed']!=''),('under',lambda v:v['reason']=='UNDER'),('below',lambda v:v['armed']!='' and f(v)<f(v,'goal')-1e-7)]:assert int(z[j])==sum(cond(v) for v in a),(k,j)
  raw.append([k,label,per,n,modes[mode]]+cols(z,'count w wr end net dd low held avg gross fee slip fund reb60 reb65 winAvg lossAvg largestLoss streak same tp minTP ethN eth btcN btc fails raised armed locks under below rawTrailDiff beyond head'))
  if per!='all':
   if g=='all' and per!='complete':month.append([per,n,modes[mode]]+cols(z,'count w wr net end low dd tp minTP below'))
   continue
  eq(sum(D[k].values()),z['net']);cash=100;seq=[];bymo=co.defaultdict(list);cur=long=under=0;start=end=''
  for date,change in sorted(D[k].items()):
   cash+=change;seq.append(round(cash,5));bymo[date[:7]].append(change)
   if cash<100-.0000001:
    if not cur:beg=date
    cur+=1;under+=1
    if cur>long:long=cur;start=beg;end=date
   else:cur=0
  days[k]=[100]+seq
  if mode!='base':continue
  cash=100
  for mo,v in bymo.items():
   monthly.append([label,n,mo,sum(i['opened'].startswith(mo) for i in a),cash,sum(v),cash+sum(v)]);cash+=sum(v)
  draw.append([label,n,len(seq),under,long,start,end,agg(sorted(a,key=f,reverse=True)[:5]),agg(sorted(a,key=f,reverse=True)[5:])])
  for coin in ['BTCUSDT','ETHUSDT']:
   for side in ['1','-1']:
    b=[r for r in a if r['s']==coin and r['d']==side]
    parts.append([label,n,coin,'多' if side=='1' else '空',*signs(b),sum(v['reason']=='SL' for v in b)])
  for r in a:
   if n in ['C','S','E','EB','EBR','SEBR']:
    history.append([label,n,r['s'],'多' if r['d']=='1' else '空',r['type'],r['signal'],r['opened'],r['closed'],r['reason']]+cols(r,'equity margin N entry exit stop take goal gross fee slip fund net peerER peerDir armNet peak lock'))
   if r['armed']:
    arm.append([label,n,r['s'],r['opened'],(dt.utcfromtimestamp(int(r['armed'])/1000)+td(hours=8)).isoformat(' ',timespec='minutes'),r['closed'],r['reason']]+cols(r,'goal armNet peak lock net')+[f(r)-f(r,'armNet'),int(f(r)<f(r,'goal')-1e-7)])
 for n in names:
  z=get(g,n)
  summary.append([label,n]+cols(z,'count w wr end net low dd avg fee slip fund reb60 reb65 held largestLoss tp minTP armed under below eth btc')+[f(get(g,n,m),'end') for m in ('double','late','strict','noBTC','clip')]+[f(get(g,n,'base','complete'),'end') if g!='new' else None])
 for step in plan['plan']:
  p=step['step'];fr=step['prev'];to=step['test']
  def idx(n):
   a=tr(g,n);v={(r['s'],r['d'],r['origin'],r['type']):r for r in a};assert len(v)==len(a);return v
  a,b=idx(fr),idx(to)
  both=sorted(a.keys()&b.keys());lost=sorted(a.keys()-b.keys());extra=sorted(b.keys()-a.keys())
  v=sum(f(b[j])-f(a[j]) for j in both);u=agg([a[j] for j in lost]);t=agg([b[j] for j in extra])
  gain=f(get(g,to))-f(get(g,fr));eq(gain,t-u+v)
  diff.append([label,p,fr,to,len(both),v,len(lost),u,len(extra),t,gain])
  for j in sorted(a.keys()|b.keys(),key=lambda k:(k[2],k[0],k[1],k[3])):
   old,new=a.get(j,{}),b.get(j,{})
   row=[label,p,fr,to,*j,'移除' if not new else '新增' if not old else '共同']+[v.get(k,'') for v in (old,new) for k in ('opened','closed','reason','net')]
   signal.append(row)
   if new.get('reason')=='FAIL' and p==1:less.append(row)
for step in plan['plan']:
 n=step['test'];fr=step['prev']
 def series(i):
  a=get('dev',i)
  return [f(a,'end'),f(a,'dd'),f(get('dev',i,'double'),'end'),f(get('dev',i,'base','complete'),'end')]+[f(get('dev',i,'base','part'+str(j))) for j in (1,2,3)]
 a,b=series(fr),series(n);yes=sum(v>w+1e-7 for v,w in zip(b[4:],a[4:]))
 check=[b[0]>a[0]+1e-7,b[1]<=a[1]+1e-7,b[2]>=a[2]-1e-7,b[3]>=a[3]-1e-7,yes>=2]
 assert check==step['conditions'] and all(check)==step['pass']
 steps.append([step['step'],fr,n,*b,yes,'保留' if all(check) else '退回',step['keep'],f(get('new',n),'end'),f(get('all',n),'end')])
for n in names:
 for m in ['base','double']:
  a=[v for v in month if v[1:3]==[n,modes[m]]];assert len(a)==len({i[0] for i in a})==23
  gate.append([n,modes[m],len(a),sum(x[6]>0 for x in a),sum(x[3]>=40 for x in a),sum((x[5] or 0)>=75 for x in a),sum(x[3]>=40 and (x[5] or 0)>=75 for x in a),min(x[3] for x in a),max(x[3] for x in a),st.median(x[6] for x in a),min(x[6] for x in a),max(x[6] for x in a)])
table('完整情景','索引 区间 周期 方案 情景 笔数 净胜 净胜率百分比 期末 净利 回撤百分比 最低权益 持仓百分比 单均 毛利 手续费 滑点 资金费 返60 返65 平均赢 平均亏 最差一笔 连亏 同向 主动止盈 最低止盈 ETH空数 ETH空净利 BTC空数 BTC空净利 失效 调保护 跟踪 达标跟踪退出 跟踪跌破 所有跟踪未达 跟踪原数量变化 估价越界 最低维保余量',raw)
table('顺序自查','步骤 前版 本次 期末 回撤百分比 双倍成本期末 截至11月底期末 前段净利 中段净利 后段净利 改善段数 结论 保留版本 新两月期末 全期余额',steps)
table('策略对照','区间 方案 笔数 净胜 胜率百分比 期末 净利 最低 回撤百分比 单均 手续费 滑点 资金费 返60 返65 持仓百分比 最差交易 主动止盈 最低主动止盈 跟踪数 保护退出低于目标 跟踪所有低于目标 ETH空净利 BTC空净利 双倍成本期末 延迟期末 严格挂单期末 无BTC空期末 止损估价修正期末 完整月连续期末',summary)
table('独立月份','月份 方案 情景 笔数 净胜 胜率百分比 净利 期末 最低 回撤百分比 主动止盈 最低止盈 未达跟踪',sorted(month))
table('月度门槛','方案 情景 月数 盈利月 满40笔 满75胜率 同时达标 最少笔数 最多笔数 净利中位 最差 最好',gate)
table('逐月连续','区间 方案 月份 入场 期初 变化 期末',monthly)
table('低于本金和利润集中','区间 方案 天数 水下天数 最长连续 起始 终止 前五笔 其余',draw)
table('币种方向','区间 方案 币种 方向 笔数 净胜 净利 手续费 滑点 资金费 硬止损',parts)
table('成交变化','区间 步骤 前版 本次 共同笔数 共同变化 移除数 移除单原净利 新增数 新增净利 总差额',diff)
pairhead='区间 步骤 前版 本次 币种 方向 原始时间 类型 对应 原入 原出 原原因 原净利 新入 新出 新原因 新净利'
table('信号配对',pairhead,signal);table('提前止损对照',pairhead,less)
table('逐笔交易','区间 方案 币种 方向 类型 信号 开仓 平仓 原因 权益 保证金 仓位 入场价 平仓价 止损 止盈 净利底线 毛利 手续费 滑点 资金费 净利 另币效率 另币方向 触发净利 触发后峰值 保护线',history)
table('移动止盈核对','区间 方案 币种 入场 触发 出场 出场原因 底线 触发净利 峰值 保护线 实际净利 差额 未达',arm)
print('PASS accounting',len(S),'cases',alln,'trade rows',len(arm),'trails',winner)
for r in steps:print(*r)
for r in gate:
 if r[0] in ['C',winner]:print(*r)

# Group net outcomes by entry month without resetting position or equity.
from statistics import median
ledger=rd('out/all-orders.csv')
fullm=[];grouped=[];hits=[]
for n in names:
 key='all_all_'+n+'_base'
 a=sorted([x for x in ledger if x['key']==key],key=lambda x:(int(x['in']),int(x['other'] or 0),x['s']))
 months=sorted(z[2] for z in monthly if z[:2]==['完整连续',n])
 assert len(months)==24
 candidate=[]
 for m in months:
  entries=[x for x in a if x['opened'].startswith(m)]
  ct=len(entries);wins=sum(float(x['net'])>0 for x in entries)
  assert ct==next(z[3] for z in monthly if z[:3]==['完整连续',n,m])
  candidate.append([n,m,int(m!=months[-1]),ct,wins,100*wins/ct if ct else None,agg(entries),sum(not x['closed'].startswith(m) for x in entries)])
 fullm+=candidate
 eq(sum(x[6] for x in candidate),agg(a))
 counts=[x[3] for x in candidate[:-1]]
 pairs=[]
 for i,v in enumerate(a):
  for u in a[:i]:
   if u['s']==v['s'] or u['d']!=v['d'] or min(int(u['out']),int(v['out']))<int(v['in']):continue
   if int(u['out'])==int(v['in']) and not int(v['other']):continue
   value=float(u['net'])+float(v['net'])
   pairs.append([n,u['s'],u['opened'],v['s'],v['opened'],'多' if v['d']=='1' else '空',float(u['net']),float(v['net']),value,100*value/float(u['equity'])])
 same=next(int(x['same']) for x in rd('out/all-stats.csv') if x['key']==key)
 assert len(pairs)==same,(key,len(pairs),same)
 hits+=pairs
 grouped.append([n,len(a),median(counts),max(counts),sum((x[5] or 0)>=75 for x in candidate[:-1]),sum(x[3]>=40 and (x[5] or 0)>=75 for x in candidate[:-1]),sum(float(x['net']) < -float(x['margin']) for x in a),min(100*float(x['net'])/float(x['equity']) for x in a),same,min(x[-1] for x in pairs)])
 if n in ('C','EB','EBR'):print('PASS combined',*grouped[-1])
table('连续开仓月份','方案 月份 完整月 笔数 净胜 胜率百分比 整笔净利 跨月',fullm)
table('连续账户风险','方案 笔数 开仓中位 月最多 达标胜率月 同时达标 亏超保证金 单笔最差百分比 同向次数 同向最差百分比',grouped)
table('同向重叠','方案 先开币种 先开时间 后开币种 后开时间 方向 前笔净利 后笔净利 合计 相对首笔前权益百分比',hits)
