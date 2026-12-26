from prep import *
import collections as c,statistics as st,csv,io,json
def rd(p):
 with Path(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def num(z,k='net'):return float(z[k])
def eq(x,y,limit=.000006):assert abs(float(x)-float(y))<limit,(x,y)
def val(v):return round(float(v),6) if v!='' else ''
def vs(z,ks):return [val(z[k]) for k in ks.split()]
def emit(name,head,rows):
 b=io.StringIO(newline='');w=csv.writer(b);w.writerow(head.split())
 for row in rows:assert len(row)==len(head.split()),(name,row);w.writerow(row)
 store('reports/'+name+'.csv',b.getvalue().encode('utf-8-sig'))
def calc(a):return len(a),sum(num(i)>0 for i in a),val(sum(num(i) for i in a))
def agg(a,k='net'):return sum(num(i,k) for i in a)
groups=['continuous','isolated','fresh']
labels=dict(zip(groups,['连续长段','已知两月','新增检验']))
models={'A':'原版','C':'确认后等一根','L':'等价格改善','H':'先等价格再确认','LP':'L 加延迟反手','R':'只做二次试探','V':'只做缩量二试','LR':'L 加二次试探','LV':'L 加缩量二试','J':'等到第 14 分钟','K':'等待并核对成交成本','JR':'延长等待加二试','B4':'L 加四小时方向'}
def get(g,m,cost='5_6_1',period='all'):return S[f'{g}_{period}_{m}_{cost}']
def rows(g,m):return B[get(g,m)['key']]
S={};B={};D={};W=c.defaultdict(list);comparisons=0;matched=0
full=[];month=[];orders=[];trace=[];summary=[];drop=[];rolling=[];gates=[];xview=[];delta=[];segment=[]
for g in groups:
 b=c.defaultdict(list);dc=json.loads(Path('out/'+g+'-daily.json').read_bytes())
 for a in rd('out/'+g+'-orders.csv'):b[a['key']].append(a)
 events=rd('out/'+g+'-trace.csv');counts=c.Counter(i['reason'] for i in events)
 trace.append([labels[g],len(events)]+[counts[j] for j in ['hard','out','mid','trend','expired','end','normal','quiet']])
 for a in rd('out/'+g+'-windows.csv'):W[g,a['id']].append(a)
 old={};ob=c.defaultdict(list)
 if g!='fresh':
  for p in ['-','-extra.']:
   for a in rd('prior/out/'+g+p+'stats.csv'):old[a['key']]=a
   for a in rd('prior/out/'+g+p+'orders.csv'):ob[a['key']].append(a)
 for z in rd('out/'+g+'-stats.csv'):
  k=z['key'];n=z['id'];t=b[k];day=dc[k];label=labels[g]
  assert k not in S and int(z['lev'])==100 and int(z['n'])==len(t) and int(z['w'])==sum(num(i)>0 for i in t)
  if t:eq(num(z,'wr'),100*int(z['w'])/len(t))
  else:assert z['wr']==''
  for a,h in [('gross','gross'),('fees','fee'),('slippage','slip'),('net','net'),('fund','fund')]:eq(num(z,a),agg(t,h))
  eq(num(z,'net')+100,z['end']);eq(sum(day.values()),z['net'])
  for p in ('60','65'):eq(num(z,'end')+num(z,'fees')*int(p)/100,z['reb'+p])
  opened={}
  for v in sorted(t,key=lambda j:int(j['entryMs'])):
   opened={s:end for s,end in opened.items() if end>int(v['entryMs'])}
   assert v['s'] not in opened and len(opened)<2 and v['s'] in ('BTCUSDT','ETHUSDT')
   opened[v['s']]=int(v['exitMs'])
   assert z['from']<=v['setup']<=v['origin']<=v['signal']<v['entryTime']<=v['exitTime']<=z['to']
   eq(num(v,'N'),100*num(v,'margin'));eq(num(v,'goal'),max(4,.8*num(v,'margin')))
   assert num(v,'margin')<=num(v,'before')*.05+1e-7
   eq(num(v,'gross')-num(v,'slip')-num(v,'fee')+num(v,'fund'),num(v))
   eq(num(v,'q')*(num(v,'exit')-num(v,'entry'))-num(v,'fee')+num(v,'fund'),num(v))
   if v['why']=='TP':assert num(v)>=num(v,'goal')-1e-7
   if v['second']=='1':
    assert v['setup']<v['first']<v['signal'] and num(v,'er')<.30000001
    if n.rstrip('0') in ['V','LV']:assert num(v,'volratio')<1.00000001
   if n.endswith('0'):assert not(v['s']=='BTCUSDT' and v['d']=='-1')
  if k in old:
   comparisons+=1;assert len(ob[k])==len(t)
   for a,h in zip(ob[k],t):
    assert [a[i] for i in ['s','d','entryMs','exitMs','reason']]==[h[i] for i in ['s','d','entryMs','exitMs','why']]
    eq(a['net'],h['net']);matched+=1
  S[k]=z;B[k]=t;D[k]=day
  full.append([k,label,n,z['from'],z['to']]+vs(z,'fee slip delay n w wr net end dd low avg gross fees slippage fund reb60 reb65 held same streak active minTake denied n2 w2 net2 btcN btcNet sl15 sl nofit'))
  if not k.endswith('_5_6_1') or n.endswith('0'):continue
  if z['period']=='all':
   for v in t:
    if v['second']!='1':continue
    orders.append([label,n,v['s'],'多' if v['d']=='1' else '空',v['setup'],v['first'],v['signal'],v['entryTime'],v['exitTime'],v['why']]+vs(v,'volratio before margin N entry exit goal gross fee slip fund net'))
   cash=100;monthly=c.defaultdict(list)
   for date,change in sorted(day.items()):cash+=change;monthly[date[:7]].append((cash,change))
   for mo,pts in monthly.items():
    segment.append([label,n,mo,len([v for v in t if v['entryTime'].startswith(mo)]),val(pts[0][0]-pts[0][1]),val(sum(v for _,v in pts)),val(pts[-1][0]),val(min(v for v,_ in pts))])
  else:month.append([z['period'],n,models[n]]+vs(z,'n w wr net end dd low held active minTake n2 net2')+[val(dc[k][max(day)])])
for n in models:
 q=[r for r in month if r[1]==n];assert len(q)==17 and len({j[0] for j in q})==17
 gates.append([n,models[n],len(q),sum(x[6]>0 for x in q),sum(x[3]>=40 for x in q),sum(float(x[5] or 0)>=75 for x in q),sum(x[3]>=40 and float(x[5] or 0)>=75 for x in q),int(min(v[3] for v in q)),int(max(v[3] for v in q)),val(st.median(v[6] for v in q)),val(min(v[6] for v in q)),val(max(v[6] for v in q))])
 for g in groups:
  z=get(g,n);stress=get(g,n,'10_12_1');out=[labels[g],n,models[n]]+vs(z,'n w wr net end dd low avg fees slippage fund reb60 reb65 held active minTake n2 w2 net2 btcN btcNet')+vs(stress,'end dd')+[val(get(g,n,'5_6_3')['end'])]
  key=f'{g}_all_{n}0_5_6_1'
  if key in S:
   a=S[key];drop.append([labels[g],n,models[n]]+vs(z,'end dd btcN btcNet')+vs(a,'n wr end dd')+[val(num(z)-num(a))])
  out+=[val(S[key]['end']) if key in S else ''];summary.append(out)
  w=W[g,n]
  if w:
   base=W[g,'L']
   assert [j['start'] for j in w]==[j['start'] for j in base]
   dif=[num(a)-num(b) for a,b in zip(w,base)]
   rolling.append([labels[g],n,models[n],len(w),sum(num(i)>0 for i in w),sum(num(i,'n')==0 for i in w),sum(d>.00001 for d in dif),sum(abs(d)<=.00001 for d in dif),sum(d<-.00001 for d in dif),val(st.median(num(i) for i in w)),val(min(num(i) for i in w)),val(max(num(i) for i in w))])
for g in groups:
 for old,new in [('L','LR'),('L','LV'),('LR','LV'),('L','J'),('J','K'),('L','B4'),('L','H')]:
  def indexed(m):
   a=rows(g,m);u={(i['s'],i['d'],i['origin'],i['kind']):i for i in a};assert len(u)==len(a),(g,m)
   return u
  a=indexed(old);b=indexed(new);minus=sorted(set(a)-set(b));plus=sorted(set(b)-set(a));same=sorted(set(a)&set(b))
  one=agg([a[i] for i in minus]);two=agg([b[i] for i in plus]);change=sum(num(b[i])-num(a[i]) for i in same)
  eq(two-one+change,num(get(g,new))-num(get(g,old)))
  xview.append([labels[g],old,new,len(minus),val(one),len(plus),val(two),len(same),val(change),val(two-one+change)])
  for i in sorted(set(a)|set(b),key=lambda q:(q[2],q[0],q[1],q[3])):
   v,w=a.get(i,{}),b.get(i,{})
   if v and w and v['entryMs']==w['entryMs'] and v['exitMs']==w['exitMs'] and v['why']==w['why']:continue
   delta.append([labels[g],old,new,*i,'新增' if not v else '移除' if not w else '执行变化']+[j.get(k,'') for j in [v,w] for k in ['entryTime','exitTime','why','net','volratio']])
emit('策略对照','区间 编号 策略 笔数 净胜 净胜率百分比 净利 余额 回撤百分比 最低权益 单均 手续费 滑点 资金费 假设返60期末 假设返65期末 持仓时间百分比 主动止盈 最小主动止盈 二试笔数 二试净胜 二试净利 BTC空单数 BTC空净利 双倍成本余额 双倍成本回撤百分比 三分钟延迟余额 去BTC空单重算余额',summary)
emit('独立月份','月份 编号 策略 开仓 胜单 胜率百分比 净利 余额 回撤百分比 最低权益 持仓时间百分比 主动止盈 最低主动止盈 二试笔数 二试净利 月末最后一天权益变化',sorted(month))
emit('月度达标','编号 规则 月份 盈利月 达40笔月 达75月 同时达标月 最低单量 最高单量 净利中位 最差月 最好月',gates)
emit('二试逐笔','区间 版本 币种 方向 刺破 离开边界 回测确认 开仓 平仓 退出 量比 权益 保证金 仓位 入场价 出场价 净利门槛 毛利 手续费 滑点 资金费 净利',orders)
emit('信号筛选','区间 首次刺破候选 触及止损 收盘越界 已触中点 趋势改变 超时 截止 未缩量通过 缩量通过',trace)
emit('连续权益','区间 编号 月份 入场 期初 月权益变化 期末 最低日末',segment)
emit('15天独立启动','区间 编号 策略 窗口 盈利 空仓 胜L 平L 负L 净利中位 最差 最好',rolling)
emit('剔除BTC空单','区间 编号 策略 期末 回撤百分比 BTC空数 BTC空净利 删除后单量 删除后胜率 删除后余额 删除后回撤百分比 两账户余额差',drop)
emit('逐笔差异','区间 原版号 新版号 品种 方向 初始信号 类型 改动 旧入 旧出 旧退出 旧净利 旧量比 新入 新出 新退出 新净利 新量比',delta)
emit('差异来源','区间 基准 新版 移除数 移除单原净利 新增数 新增净利 共同数 共同单净利变化 合计变化',xview)
emit('完整情景','索引 区间 版本 起始 截止 费用bp 滑点bp 延迟分钟 开仓 净胜 净胜率百分比 净利 余额 回撤百分比 最低权益 单均 毛利 手续费 滑点 资金费 返60余额 返65余额 持仓时间百分比 同向重叠 最长连亏 止盈 最低止盈 拒单 二试数 二试净胜 二试净利 BTC空数 BTC空净利 早期止损 止损 目标空间不足',full)
print('PASS scenarios',len(S),'rows',sum(map(len,B.values())),'rolling',sum(map(len,W.values())),'matched cases',comparisons,'orders',matched)
for v in xview:
 if v[1:3]==['LR','LV']:print(*v)
for z in gates:print(*z)
