from pathlib import Path
import statistics as st, collections as c, csv,io,sys,math,hashlib,os,datetime
os.chdir(Path(__file__).resolve().parent)
if not __debug__:raise ValueError('禁止关闭断言')
def read(n):
 with open(n+'.csv',encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def close(a,b): assert abs(float(a)-float(b))<.00001,(a,b)
def send(file,rows):
 stream=io.StringIO()
 csv.writer(stream,lineterminator='\r\n').writerows(rows)
 b=('\ufeff'+stream.getvalue()).encode('utf8')
 p=Path(file)
 if '--save' in sys.argv and not p.exists():p.write_bytes(b)
 assert p.read_bytes()==b
 print('PASS',file,len(rows)-1,len(b),hashlib.sha256(b).hexdigest()[:12])
def tags(o):return tuple(o[f] for f in ['period','version','size','cost','delay'])
def k(o):return o['signal'],o['s'],o['dir']
trades=c.defaultdict(list);stats={}
cn={'fixed':'固定波幅','tiered':'四档波幅','surge':'强量突破','aligned':'四小时同向'}
ps={'jun-dec':'6月起连续','jun-nov':'6至11月连续','jul-dec':'7月起连续','known':'12月24日已知案例','12':'12月截至23日10时'}
col=[['进场','波幅','仓位','区间','起点北京','截止北京','成本倍数','延迟分钟','候选','已平仓','盈利笔数','胜率百分比','净损益U','65%返还后净损益U','回撤百分比','最低权益U','手续费U','滑点U','资金费U','最长连亏','风险中断时刻','最小主动止盈净额U','主动止盈数']]
signals={(v['time'],v['symbol']):v for v in read('signals')}
for src in ['','wait-','twin-']:
 t=read(src+'orders');a=read(src+'results')
 for z in t:
  trades[(src,*tags(z))].append(z)
 for g in a:
  ix=(src,*tags(g))
  stats[ix]=g
  b=trades[ix]
  assert len(b)==int(g['trades']) and sum(float(o['net'])>0 for o in b)==int(g['wins'])
  for o in b:
   assert o['start']>o['signal'] and o['end']>=o['start'] and float(o['notional'])<=500.00001
   q=signals[o['signal'],o['s']]
   assert q[o['version']]==o['dir'] and (q['fixed']=='0')==(o['new']=='1')
   if o['new']=='1' and o['version']=='surge':
    assert .25-1e-7<=float(q['ATR_pct'])<.33 and float(q['volume'])>=3 and q['setup']=='breakout'
   if o['type']=='wait':
    assert src and o['dir']=='-1' and o['s']=='BTCUSDT'
    assert (datetime.datetime.fromisoformat(o['start'])-datetime.datetime.fromisoformat(o['signal'])).seconds<3600
   if o['reason']=='TP':assert float(o['net'])>=4
   close(float(o['gross'])-float(o['fee'])-float(o['slip'])+float(o['fund']),o['net'])
   close((float(o['exit'])/float(o['entry'])-1)*float(o['dir'])*float(o['notional'])-float(o['fee'])+float(o['fund']),o['net'])
  for f,m in [('fees','fee'),('slippage','slip'),('funding','fund')]:close(g[f],sum(float(o[m]) for o in b))
  if g['riskStop']:assert g['net']==g['net65']==''
  else:
   close(g['net'],sum(float(o['net']) for o in b))
   close(float(g['net'])+.65*float(g['fees']),g['net65'])
  if g['size']=='fixed' and src=='twin-':
   assert g==stats[('wait-',*tags(g))] and b==trades[('wait-',*tags(g))]
   continue
  col.append(['BTC空等反弹' if src else '直接','' +cn[g['version']],'5U双仓' if g['size']=='fixed' else ('约1%风险单仓' if src=='wait-' else '约1%风险双仓'),ps.get(g['period'],g['period']+'月'),*[g[k] for k in ['start','end','cost','delay','signals','trades','wins','wr','net','net65','dd','low','fees','slippage','funding','longest','riskStop','minTake','tp']]])
 print('PASS',src or 'direct',len(a),len(t))
send('场景对照.csv',col)
detail=[['区间','版本','开仓规则','开仓时间','标的','方向','入场价','出场时间','出场价','原因','手续费U','滑点U','资金费U','净额U','同币同向原信号是否已有']]
for month in ['06','07','08','09','10','11']:
 for tag in ['tiered','surge','aligned']:
  for src in (['','twin-'] if tag=='surge' else ['']):
   for o in trades[src,month,tag,'fixed','1','1']:
    if o['new']!='1':continue
    detail.append([month+'月',cn[tag],'BTC空等反弹' if src else '直入',o['start'],o['s'],'多' if o['dir']=='1' else '空',o['entry'],o['end'],o['exit'],{'MOVE':'移动止损','SL':'止损','TP':'止盈','TIME':'超时','END':'期末','TURN':'方向反转'}[o['reason']],o['fee'],o['slip'],o['fund'],o['net'],'无'])
send('放宽后新增成交.csv',detail)
roll=read('rolling-new')
assert len(roll)==1400
groups=c.defaultdict(list)
for r in roll:
 groups[r['version'],r['size'],r['cost']].append(r)
 if not r['riskStop']:
  close(100+float(r['net']),r['eq']);close(float(r['eq'])+.65*float(r['fees']),r['eq65'])
 else:assert not r['eq']
for g in groups.values():
 assert len(g)==len(set(r['start'] for r in g))==175
 assert not any(int(r['closed'])>=40 and int(r['wins'])>=.75*int(r['closed']) and not r['riskStop'] for r in g)
assert len(col)==463
print('PASS monthly and rolling',len(col)-1,len(roll),'no simultaneous 40/75')
