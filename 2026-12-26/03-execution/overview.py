from prepare import *
from statistics import median
from collections import defaultdict
import csv,json,io
def rd(p):
 with Path(p).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def raw(f):
 with Path('reports',f+'.csv').open(encoding='utf-8-sig',newline='') as h:return list(csv.reader(h))[1:]
def save(n,h,rows):
 b=io.StringIO(newline='');w=csv.writer(b);w.writerow(h.split())
 for row in rows:
  assert len(row)==len(h.split());w.writerow(row)
 store('reports/'+n+'.csv',b.getvalue().encode('utf-8-sig'))
def num(x):return float(x) if x!='' else None
modes=['A','AP','C','L','H','LP','CP','AS','P','S','U','E']
names={q[1]:q[2] for q in raw('分月达标') if q[0]=='全15月'}
months=[q for q in raw('分月达标') if q[0]=='全15月']
allm=raw('单月重启')
summary=[];extra_n=0;roll=[];payload={'names':names,'modes':modes,'groups':{},'monthly':allm,'gate':months};counter=0
for g,label in [('continuous','连续跨月'),('isolated','新增两月')]:
 data={};days={};s={};out=payload['groups'][g]={}
 for kind in ['-','-extra.']:
  temp=rd('out/'+g+kind+'stats.csv')
  rawd=json.loads(Path('out/'+g+kind+'daily.json').read_bytes())
  if kind=='-extra.':
   by=defaultdict(list)
   for row in rd('out/'+g+kind+'orders.csv'):
    by[row['key']].append(row)
    assert abs(float(row['gross'])-float(row['fee'])-float(row['slip'])+float(row['fund'])-float(row['net']))<1e-6
    extra_n+=1
   for z in temp:
    a=by[z['key']]
    assert len(a)==int(z['n']) and sum(float(o['net'])>0 for o in a)==int(z['w'])
    assert abs(sum(float(o['net']) for o in a)-float(z['net']))<1e-5
  for z in temp:
   k=z['key']
   if z['period']!='all':continue
   s[k]=z;days[k]=rawd[k]
   assert abs(sum(days[k].values())-float(z['net']))<1e-6
 def get(i,mode='5_6_1'):return s[f'{g}_all_{i}_{mode}']
 for i in modes:
  a=get(i);b=get(i,'10_12_1')
  if g=='isolated' and i!='H':
   z=next(q for q in rd('out/hold-stats.csv') if q['key']=='hold_joint_100_'+i+'_5_6_1')
   assert z['n']==a['n'] and z['net']==a['net'] and z['dd']==a['dd']
  row=[label,i,names[i]]+[round(float(a[k]),5) if a[k] else '' for k in ['n','w','wr','net','end','dd','min','avg','fees','slippage','fund','exposure','reb60','reb65','active','minActive','btcNet']]+[round(float(b['end']),5),round(float(b['dd']),5)]
  summary.append(row)
  for mode,y in [('base',a),('stress',b)]:
   dates=sorted(days[y['key']]);eq=100;path=[100]
   for t in dates:
    eq+=days[y['key']][t];path.append(round(eq,4))
   assert abs(eq-float(y['end']))<1e-6
   if 'dates' not in out:out['dates']=['期初']+dates
   assert out['dates']==['期初']+dates
   out.setdefault(mode,{})[i]={**{k:num(y[k]) for k in ['end','net','dd','n','wr','fees','slippage','reb60','reb65','min','avg','fund','active','minActive','exposure','w','btcNet']},'values':path}
 win=rd('out/'+g+'-extra.15d.csv')
 for m in ['A','C','L','H']:
  z=[p for p in win if p['id']==m];v=[float(x['net']) for x in z];a=[p for p in win if p['id']=='A']
  assert [p['start'] for p in z]==[p['start'] for p in a]
  counter+=len(v)
  roll.append([label,m,names[m],len(v),sum(x>0 for x in v),sum(x>float(y['net'])+1e-6 for x,y in zip(v,a)),round(median(v),4),round(min(v),4),round(max(v),4)])
save('全部策略连续复算','区间 编号 版本 开仓 净胜 净胜率百分比 净收益 余额 最大回撤百分比 最低权益 交易均值 手续费 滑点 资金费 持仓时间百分比 返60期末 返65期末 主动止盈 最低主动止盈 BTC空贡献 双倍成本期末 双倍成本回撤百分比',summary)
save('完整区间15天比较','区间 版本 名称 窗口 盈利 胜原版 净利中位数 最差净利 最好净利',roll)
payload['roll']=roll
source=Path('template.html')
if source.exists():
 doc=source.read_text('utf8').replace('/*DATA*/null',json.dumps(payload,ensure_ascii=False,separators=(',',':')).replace('</','<\\/'))
 assert '/*DATA*/' not in doc and '<script>' in doc
 store('reports/100倍波段研究.html',doc.encode())
 print('PASS report',len(doc.encode()),sha(doc.encode()))
print('PASS additional ledger rows',extra_n,'15d checks',counter)
for a in summary:
 if a[0]=='连续跨月':print(a[1],a[3],a[5],a[7],a[8],a[-2])
for i in roll:print(*i)
