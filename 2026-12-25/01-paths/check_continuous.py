"""Offline independent ledger checks and matched run summary. No external dependencies."""
from pathlib import Path
import csv,collections,sys,io,hashlib,os,statistics as st
from datetime import datetime,timedelta
os.chdir(Path(__file__).resolve().parent)
if not __debug__: raise RuntimeError('Do not disable assertions')
def get(n):return list(csv.DictReader(Path(n).read_text(encoding='utf-8-sig').splitlines()))
def near(a,b,e=1e-5):
 assert abs(float(a)-float(b))<e,(a,b)
def fmt(n):return round(float(n),5) if n!='' else ''
def enc(data):
 b=io.StringIO()
 csv.writer(b,lineterminator='\r\n').writerows(data)
 return ('\ufeff'+b.getvalue()).encode('utf8')
def save(n,b):
 f=Path(n)
 if '--save' in sys.argv and not f.exists():
  with f.open('xb') as out:out.write(b)
 assert f.read_bytes()==b
 print('PASS',n,len(b),hashlib.sha256(b).hexdigest()[:16])
runs={r['run']:r for r in get('continuous.csv')}
trade=get('continuous-ledger.csv')
assert len(runs)==90 and len(trade)==8363 and set(t['run'] for t in trade)==set(runs)
why={'TP':'主动止盈','SL':'初始止损','MOVE':'移动保护','END':'期末','TURN':'趋势反向','TIME':'满12小时'}
sn={'C0':'原信号直接入场','C1':'仅BTC空单等反弹','C3':'多空双向都等待'}
sz={'fixed':'固定5U两仓','one':'固定5U单仓BTC优先','ethFirst':'固定5U单仓ETH优先','equity':'权益5%两仓','risk2':'风险约1%两仓','risk':'风险约1%单仓'}
result=[['试验','入场条件','保证金与仓位','单边费率bp','单边滑点bp','延迟分钟','开始北京','截止北京','已平仓','盈利笔数','胜率百分比','无返还期末U','返60%期末U','返65%期末U','最大回撤百分比','最低权益U','最长连亏','初次余额或数量受限','警戒线停算','最晚平仓北京','初始保证金中位U','第二仓已平笔数','第二仓净额U','主动止盈次数','主动止盈最低净额U','价差毛额U','手续费U','滑点U','资金费U','净损益U','最佳平仓日','剔除最佳日后净额U','6月到11月平仓净额U','12月已平净额U','6月开仓','7月开仓','8月开仓','9月开仓','10月开仓','11月开仓','12月开仓截至24日21时']]
detail=[['试验','标的','方向','信号时间','入场时间','出场时间','保证金U','名义仓位U','价差毛额U','手续费U','滑点U','资金费U','净额U','已有另一持仓','平仓原因','累计已平净额U']]
for k,r in runs.items():
 rows=[t for t in trade if t['run']==k]
 n=len(rows);w=0;streak=0;mx=0;sec=0;secnet=0;tp=[];total=0
 month=collections.Counter();ds=collections.defaultdict(float);sums=collections.defaultdict(float)
 assert n==int(r['closed'])
 for t in rows:
  e=datetime.fromisoformat(t['entry']);f=datetime.fromisoformat(t['exit']);s=datetime.fromisoformat(t['signal'])
  assert datetime.fromisoformat(r['start_cn'])<=s<e<=f<=datetime.fromisoformat(r['end_cn'])
  assert e-s>=timedelta(minutes=int(r['delay_min'])) and f-e<=timedelta(hours=12)
  v=float(t['net']);total+=v;ds[t['exit'][:10]]+=v;month[e.month]+=1
  near(100*float(t['margin']),t['notional'])
  near(v,float(t['raw_pnl'])-float(t['slip'])-float(t['fees'])+float(t['fund']))
  near(100+total,t['end_cash'])
  if t['reason']=='TP':
   tp.append(v)
   assert v>=max(4,.8*float(t['margin']))-1e-6
  if t['second']=='1':sec+=1;secnet+=v
  w+=int(v>0);streak=streak+1 if v<0 else 0;mx=max(mx,streak)
  for j in ['fees','slip','fund','raw_pnl']:sums[j]+=float(t[j])
  detail.append([k,t['symbol'],'做多' if t['side']=='1' else '做空',t['signal'],t['entry'],t['exit'],*[fmt(t[j]) for j in ('margin','notional','raw_pnl','fees','slip','fund','net')],t['second'],why[t['reason']],fmt(total)])
 for j in ['fees','slip','fund']:near(sums[j],r[j])
 near(sums['raw_pnl'],r['raw_price_pnl'])
 assert w==int(r['wins']) and mx==int(r['max_losing_run']) and len(tp)==int(r['TP_count'])
 assert sec==int(r['second_n'])
 near(secnet,r['second_net']);near(w*100/n,r['win_pct'])
 if tp:near(min(tp),r['minTP'])
 if r['breach']:
  assert not r['end0'] and not r['net'] and not r['end60'] and not r['end65']
 else:
  near(total,r['net'])
  for j,p in [('end0',0),('end60',.6),('end65',.65)]:near(100+total+p*sums['fees'],r[j])
 best=max(ds,key=ds.get)
 result.append([k,sn[r['signal']],sz[r['size']],r['fee_bp'],r['slip_bp'],r['delay_min'],r['start_cn'],r['end_cn'],n,w,*[fmt(r[u]) for u in ['win_pct','end0','end60','end65','dd_pct','lowest']],mx,r['first_denied'],r['breach'],r['last_close'],fmt(st.median(float(t['margin']) for t in rows)),sec,fmt(secnet),len(tp),*[fmt(r[u]) for u in ['minTP','raw_price_pnl','fees','slip','fund','net']],best,fmt(total-ds[best]) if not r['breach'] else '',fmt(r['realized_excl_dec']),fmt(r['dec_realized']),*[month[m] if not r['breach'] else '' for m in range(6,13)]])
assert all(len(r)==len(result[0]) for r in result)
assert all(len(r)==len(detail[0]) for r in detail)
assert sum(bool(r['breach']) for r in runs.values())==8
save('不补钱连续试验-90组.csv',enc(result))
save('连续试验逐笔-8363行.csv',enc(detail))
print('PASS 90 continuous paths / 8363 closes / 8 risk stops')
