from prepare import *
import csv,io,json,statistics as st,collections as co,datetime as dt,math
def rd(n):
 with open('out/'+n+'.csv',encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def table(n,header,rows):
 t=io.StringIO(newline='');w=csv.writer(t);w.writerow(header.split())
 for r in rows:
  assert len(header.split())==len(r),(n,r)
  w.writerow([round(v,7) if isinstance(v,float) else v for v in r])
 write('reports/'+n+'.csv',t.getvalue().encode('utf-8-sig'))
def val(x,k='net'):return float(x[k]) if x[k] else None
def total(a,k='net'):return math.fsum(val(x,k) for x in a)
def same(a,b):assert abs(a-b)<.00001,(a,b)
def won(a):return sum(val(x)>0 for x in a)
def wr(a):return won(a)*100/len(a) if a else None
def cols(x,k):return [val(x,j) for j in k.split()]
def fold(a):return [len(a),won(a),wr(a),*[total(a,k) for k in 'gross fee slip fund net'.split()],total(a)/len(a) if a else None]
stats={x['key']:x for x in rd('stats')};fil={x['key']:x for x in rd('filters')};orders=co.defaultdict(list)
for x in rd('orders'):
 assert x['maker'] in ('0','1')
 same(val(x,'gross')-val(x,'slip')-val(x,'fee')+val(x,'fund'),val(x))
 same(val(x,'goal'),max(4,.8*val(x,'margin')))
 assert x['reason']!='TP' or val(x)>=val(x,'goal')-1e-7
 mult=2 if x['key'].endswith('_double') else 1
 same(val(x,'entryFee'),val(x,'N')*(.0002 if x['maker']=='1' else .0005)*mult)
 same(val(x,'fee'),val(x,'entryFee')+abs(val(x,'q'))*val(x,'exit')*.0005*mult)
 orders[x['key']].append(x)
mo=rd('monthly');qu=rd('quarter')
assert (len(stats),len(mo),len(qu))==(375,690,240)
for k,x in stats.items():
 a=orders[k]
 same(total(a),val(x));same(val(x,'end'),100+val(x))
 assert len(a)==int(x['count']) and won(a)==int(x['w'])
 if a:same(wr(a),val(x,'wr'))
 else:assert x['wr']==''
 for field in ['fee','slip','fund']:same(total(a,field),val(x,field))
 same(total(a,'gross'),val(x,'raw'));same(total(a),val(x,'rangeNet')+val(x,'oldNet'))
 assert int(fil[k]['opened'])==int(x['range'])
def key(n,p='full',m='base'):return p+'_'+n+'_'+m
def get(n,p='full',m='base'):return stats[key(n,p,m)]
def book(n,p='full',m='base'):return orders[key(n,p,m)]
daily=json.loads(Path('out/daily.json').read_text())
names=list(daily)
assert len(names)==15
labels=dict(zip(names,['上轮双币确认','独立震荡','趋势加震荡','仅越界收回','震荡加量能确认','禁止同向第二仓','同向第二仓减半','叠加版禁同向','按环境切换','只在震荡时补单','独立环境过滤','切换版禁同向','普通趋势信号全挂单','独立震荡挂单','仅新增震荡单挂单']))
assert names==['EB','W','J','X','V','D','H','JD','T','F','G','TD','M','P','JP']
perf=[];monthly=[];gates=[];attr=[];pairs=[];cash=[];joint=[];stress=[];history=[];gaps=[];mis=[];chart={}
periods={'full':'原全期','dev':'2025年','check':'2026年1至11月','dec':'12月前段','gap':'旧包延伸','new':'新增46小时45分','extend':'连续至26日'}
def idx(a):
 t={(x['s'],x['d'],x['signal'],x['type']):x for x in a if x['type']!='range'}
 assert len(t)==sum(x['type']!='range' for x in a);return t
for n in names:
 x=get(n);a=book(n);c=100;curve=[100]
 for z in daily[n].values():c+=z;curve.append(round(c,4))
 same(c,val(x,'end'));assert len(curve)==723;chart[n]=curve
 for p,period in periods.items():
  z=get(n,p);perf.append([n,labels[n],period]+cols(z,'count w wr end net dd low avg held same range rangeNet oldN oldNet raw fee slip fund reb60 reb65 tp minTP maker quotes offTape'))
 for p in ['full','dev','check','new']:
  z=get(n,p)
  stress.append([n,periods[p],val(z,'end'),val(z,'reb60'),val(z,'reb65'),*[val(get(n,p,k),'end') for k in ('double','late','strict')],val(get(n,p,'double'),'dd')])
  b=book(n,p)
  for part,group in [('全部',b),('趋势',[v for v in b if v['type']!='range']),('震荡',[v for v in b if v['type']=='range'])]:
   if group:cash.append([n,periods[p],part,*fold(group),total(group)+.65*total(group,'fee'),sum(val(t,'gross')>0 and val(t)<=0 for t in group)])
  for cause in ['TP','SL','OUT','TIME','END']:
   subset=[z for z in b if z['type']=='range' and z['reason']==cause]
   if subset:attr.append([n,periods[p],cause,*fold(subset)])
  A=idx(book('EB',p));B=idx(b)
  shared=set(A)&set(B);gone=set(A)-set(B);extra=set(B)-set(A)
  old=math.fsum(val(A[i]) for i in gone);fresh=math.fsum(val(B[i]) for i in extra);change=math.fsum(val(B[i])-val(A[i]) for i in shared)
  diff=total(b)-total(book('EB',p))
  same(change-old+fresh+val(get(n,p),'rangeNet'),diff)
  joint.append([n,periods[p],len(shared),change,len(gone),old,len(extra),fresh,val(get(n,p),'rangeNet'),diff])
  for i in sorted(gone):mis.append([n,periods[p],A[i]['s'],A[i]['opened'],A[i]['reason'],val(A[i])])
  for r in b:
   if p in ['new','full']:
    history.append([n,periods[p],r['s'],'多' if r['d']=='1' else '空',r['type'],r['opened'],r['closed'],r['reason'],'挂单' if r['maker']=='1' else '市价',*cols(r,'equity margin N entry exit stop take goal gross fee slip fund net')])
 for t in ['base','double']:
  months=[v for v in mo if v['n']==n and v['m']==t]
  quarters=[v for v in qu if v['n']==n and v['m']==t]
  assert len(months)==23 and len(quarters)==8
  entries=book(n,'full',t);counts=[];wr75=0;wins40=0
  for z in months:
   month=z['period'];part=[v for v in entries if v['opened'].startswith(month)]
   counts.append(len(part));ok=bool(part and wr(part)>=75)
   wr75+=int(ok);wins40+=int(ok and len(part)>=40)
   monthly.append([n,t,month,len(part),won(part),wr(part),total(part),*cols(z,'count w wr net dd range rangeNet')])
  gates.append([n,t,st.median(counts),max(counts),sum(v>=40 for v in counts),wr75,wins40,won(months),sum(int(v['count'])>=40 for v in months),sum(int(v['count'])>=40 and val(v,'wr')>=75 for v in months),st.median(val(v) for v in months),min(val(v) for v in months),won(quarters),min(val(v) for v in quarters)])
  assert not wins40
 b=sorted(a,key=lambda v:(int(v['in']),int(v['other'])))
 q=[]
 for i,v in enumerate(b):
  for u in b[:i]:
   if int(u['out'])<=int(v['in']) or u['d']!=v['d']:continue
   net=val(u)+val(v)
   q.append([n,u['s'],u['opened'],v['s'],v['opened'],'多' if v['d']=='1' else '空',val(u),val(v),net,100*net/val(u,'equity')])
 assert len(q)==int(x['same']);pairs+=q
 gaps.append([n,len(q),min((r[-1] for r in q),default=None),sum(r[-1]<0 for r in q),sum(val(v)<-val(v,'margin') for v in a),min(100*val(v)/val(v,'equity') for v in a),sum(v['reserved']=='1' for v in a)])
for base,ref,mode in [('J','EB','both'),('D','EB','trend'),('T','J','both'),('T','EB','both'),('M','EB','trend'),('P','W','range'),('H','EB','trend')]:
 for p in ['dev','check']:
  a,b=get(base,p),get(ref,p)
  win=[val(a)>val(b),val(a,'dd')<=val(b,'dd'),val(get(base,p,'double'))>=val(get(ref,p,'double'))]
  if mode!='trend':win.append(val(a,'rangeNet')>0)
  if mode=='both':win.append(int(a['count'])>int(b['count']))
  print(base,ref,p,''.join('+' if v else '-' for v in win))
table('全期和分段','版本 名称 期间 笔数 净胜 胜率百分比 期末 净利 回撤百分比 最低权益 单均 持仓百分比 同向重叠 震荡笔数 震荡净利 趋势笔数 趋势净利 毛利 手续费 滑点 资金收支 返60期末 返65期末 主动止盈 最小止盈 挂单成交 挂单信号 止损估价越界',perf)
table('成本压力','版本 期间 期末 返60 返65 双倍成本 延迟3分钟 严格挂单 双倍回撤百分比',stress)
h='笔数 净胜 胜率百分比 毛利 手续费 滑点 资金收支 净利 均值'
table('毛利与成本','版本 期间 来源 '+h+' 返65净利 毛赚净亏笔数',cash)
table('震荡退出','版本 期间 平仓原因 '+h,attr)
table('与原版配对','版本 期间 共同信号 共同信号净利变化 缺少趋势数 缺少趋势原净利 新增趋势数 新增趋势净利 新增震荡净利 账户净利变化',joint)
table('缺少趋势明细','版本 期间 币种 原开仓 原离场 原净利',mis)
table('双币重叠','版本 首币 首开 后币 后开 方向 首笔 后笔 两单净利 占首单前权益百分比',pairs)
table('持仓风险','版本 同向次数 最差同向百分比 同向亏损组 亏超保证金 单笔最差百分比 同向预留数',gaps)
table('逐笔明细','版本 期间 币种 方向 类型 开仓 平仓 原因 成交 权益 保证金 名义价值 入场价 出场价 原止损 原止盈 最低止盈净利 毛利 手续费 滑点 资金收支 净利',history)
table('逐月核对','版本 情景 月份 连续笔数 连续胜 连续胜率百分比 按入场月整笔净利 重启笔数 重启胜 重启胜率百分比 重启净利 重启回撤百分比 重启震荡数 重启震荡净利',monthly)
table('达标与分段','版本 情景 月笔数中位 连续最多 连续满40 连续达75 连续同时达标 重启盈利月 重启满40 重启同时达标 重启净利中位 重启最差 90天盈利段 90天最差',gates)
print('PASS MAIN',len(history),'rows',len(pairs),'pairs')
if __name__=='__main__':
 for n in ['EB','W','J','H','D','T','P']:
  for v in [gates,joint,cash]:
   print(*[round(z,3) if isinstance(z,float) else z for z in next(q for q in v if q[0]==n)])
