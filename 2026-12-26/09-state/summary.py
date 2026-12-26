from common import *
from statistics import mean,median
from datetime import datetime,timedelta
import collections as co, math
from prior.audit.verify_pairs import read_rows,validate
from audit.seven import audit
def f(z,k='net'):return float(z[k]) if z[k] else None
def pick(z,keys):return [f(z,k) for k in keys.split()]
def tot(a,k='net'):return math.fsum(f(z,k) for z in a)
def wins(a):return sum(f(z)>0 for z in a)
def eq(a,b):assert abs(a-b)<1e-6,(a,b)
def both(n):return rd('out/history-'+n+'.csv')+rd('out/hold-'+n+'.csv')
names=dict(EB='原趋势',V='原放量震荡',A='宽幅空间',B='放量收回',C='区间往返',D='双币反弹',E='少碰边界',R='评分筛选',EV='趋势加全部震荡',ER='趋势加筛选震荡')
labels=dict(check='2026年1至11月验证',hold='2024年12月留出',clean='留出去尾100小时',dev='2025年训练',recent='12月1日至23日10时',gap='后续35小时',new='最近七笔区间',year='2026年连续至26日',full='含训练的旧全期')
stats={r['key']:r for r in both('stats')}
signals={(r['s'],r['t']):r for r in both('signals')}
books=co.defaultdict(list)
for x in both('orders'):books[x['key']].append(x)
def at(g,n,m='base'):return stats['_'.join([g,n,m])]
def book(g,n,m='base'):return books['_'.join([g,n,m])]
assert len(stats)==270 and len(signals)==11383
tp=0
for pre in ('history','hold'):
 for key,rows in read_rows(Path('out/'+pre+'-orders.csv')).items():
  # D in the prior file named a same-side block. Here D is joint rebound.
  amount,cnt,same,_,_,_=validate(key.replace('_D_','_sync_'),rows)
  z=stats[key]
  eq(amount,f(z,'balance'));eq(cnt,f(z,'tp'));eq(same,f(z,'same'));tp+=cnt
  for p in rows:
   assert p['margin']<=p['equity']*.05+1e-6 and p['equity']*.05-p['margin']<p['entry']*(.0001 if p['s']=='BTCUSDT' else .001)/100+1e-6
   if p['type']=='range':
    y=signals[p['s'],p['signal']];assert int(y['t'])+60000<=p['in'] and f(y,'ratio')>=1
    eq(f(p,'score'),f(y,'score'))
    n=z['n']
    if n not in ['V','EV']:assert y['R' if n=='ER' else n]=='1'
   eq(float(p['gross'])-p['fee']-float(p['slip'])+p['fund'],p['net'])
for k,z in stats.items():
 a=books[k];eq(tot(a),f(z));assert len(a)==int(z['count']) and wins(a)==int(z['w'])
 eq(f(z,'net'),f(z,'rangeNet')+f(z,'oldNet'));eq(f(z,'reb65'),f(z,'balance')+.65*f(z,'fee'))
 assert (not a)==(z['wr']=='')
print('PASS accounts',len(stats),'orders',sum(len(a) for a in books.values()),'TP',tp)
per=[];summary=[];curve={};trades=[];score=[];tg=[];counts=[];periods=[]
days={k:v for pre in ['history','hold'] for k,v in json.loads(Path('out/'+pre+'-days.json').read_bytes()).items()}
for g,title in labels.items():
 for n,name in names.items():
  for m,label in [('base','标准'),('double','双倍'),('late','延迟')]:
   z=at(g,n,m);key=z['key'];a=book(g,n,m)
   per.append([title,n,name,label,z['start'],z['end'],*pick(z,'count w wr balance net dd low avg held gross fee slip fund reb65 range rangeNet old oldNet same streak tp minTP offTape')])
   if m!='base':continue
   vals=[100]
   for q,d in sorted(days[key].items()):vals.append(vals[-1]+d)
   eq(vals[-1],f(z,'balance'));curve[g+'_'+n]=[round(v,4) for v in vals]
   for p in a:
    trades.append([title,n,p['s'][:3],'多' if p['d']=='1' else '空',p['opened'],p['closed'],p['reason'],p['type'],*pick(p,'score ratio equity margin N entry exit stop take goal gross fee slip fund net')])
  a=at(g,n)
  summary.append([title,n,name,*pick(a,'count w wr balance net dd low range rangeNet oldNet reb65'),f(at(g,n,'double'),'balance'),f(at(g,n,'late'),'balance')])
  if g=='check':
   for kind in ('months','blocks'):
    group=[r for r in rd('out/'+kind+'.csv') if r['n']==n and r['m']=='base']
    assert len(group)==11
    counts.append([n,kind,wins(group),sum(f(x)<0 for x in group),sum(int(x['count'])==0 for x in group),max(int(x['count']) for x in group),sum(int(x['count'])>=40 for x in group),sum(f(x,'wr') is not None and f(x,'wr')>=75 for x in group),sum(int(x['count'])>=40 and f(x,'wr')>=75 for x in group),min(f(x) for x in group)])
    for t in group:
     mo=t['g'];periods.append([n,kind,mo,*pick(t,'count w wr net dd rangeNet')])
   count=[]
   for mo in range(1,12):
    t='2026-%02d'%mo
    b=[p for p in book(g,n) if p['opened'].startswith(t)]
    win=wins(b)
    count.append([n,t,len(b),win,100*win/len(b) if b else None,tot(b),int(len(b)>=40 and win>=.75*len(b))])
   eq(sum(v[5] for v in count),f(a));tg+=count
assert not any(v[-1] for v in tg)
for g in ['dev','check','hold','clean']:
 z=at(g,'V')
 epoch=datetime(1970,1,1,8)
 date=lambda k:int((datetime.fromisoformat(z[k])-epoch).total_seconds()*1000)
 lo=date('start');hi=date('end')
 allx=[v for v in signals.values() if lo<=int(v['t'])<hi and v['exit'] and int(v['exit'])<hi and v['why']!='END']
 for tag in ['全部','1','2','3','4','5','A','B','C','D','E','R']:
  b=[q for q in allx if tag=='全部' or (q['rank']==tag if tag.isdigit() else q[tag]=='1')]
  if not b:continue
  score.append([labels[g],tag,len(b),wins(b),100*wins(b)/len(b),mean(f(v,'score') for v in b),mean(f(v,'bp') for v in b),median(f(v,'bp') for v in b),len(set(x['date'][:10] for x in b))])
  if tag in ['全部','5','R']:print(g,tag,*[round(x,3) if isinstance(x,float) else x for x in score[-1][2:]])
z=audit(Path('prior'),False)
put('out/seven.json',json.dumps(z,ensure_ascii=False,allow_nan=False,indent=2))
seven=[]
for v in sorted(book('new','V'),key=lambda q:q['in']):
 t=signals[v['s'],v['signal']]
 seven.append([v['s'][:3],v['opened'],'多' if v['d']=='1' else '空',v['reason'],f(v),*pick(t,'ratio recovery width room er pressure peer5 score'),','.join(k for k in 'ABCDER' if t[k]=='1') or '无'])
assert len(seven)==7 and len(z['groups'])==4
eq(sum(x[4] for x in seven),f(at('new','V')))
table('最近七笔','币种 开仓时间 方向 出场 净利 量比 收回比例 六小时宽度百分比 目标空间百分比 方向效率 反向冲击 另一币变化 预测基点 通过规则',seven)
table('策略比较','区间 版本 规则 笔数 净胜 胜率百分比 期末 净利 回撤百分比 最低权益 震荡笔数 震荡净利 原趋势净利 返65期末 双倍期末 延迟期末',summary)
table('分段与压力','区间 版本 规则 成本 开始 结束 笔数 净胜 胜率百分比 期末 净利 回撤百分比 最低权益 单均 持仓占比 毛利 手续费 滑点 资金收支 返65期末 震荡笔数 震荡净利 原趋势笔数 原趋势净利 同向次数 连亏 主动止盈 最低止盈 止损估价越界',per)
table('逐笔交易','区间 版本 币种 方向 入场 平仓 原因 类型 评分基点 量比 权益 保证金 仓位 开价 平价 止损 止盈 底线 毛利 手续费 滑点 资金费 净利',trades)
table('分数与兑现','样本 分组 候选数 净胜 胜率百分比 预测均值基点 实际均值基点 实际中位基点 覆盖天数',score)
table('连续账户逐月','版本 月份 笔数 净胜 胜率百分比 入场月整笔净利 同时达标',tg)
table('独立重启','版本 划分 起点 笔数 净胜 胜率百分比 账户净利 回撤百分比 震荡净利',periods)
table('重启统计','版本 划分 盈利 亏损 无单 最多笔数 满40 满75 同时达标 最差净利',counts)
print('PASS gates',len(tg),sum(v[-1] for v in tg),len(trades))
