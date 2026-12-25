"""Verify offline leverage runs. python -B -X utf8 verify.py [--full]"""
import csv, collections as c, io, os, sys, hashlib, statistics, subprocess, shutil
from datetime import datetime,timedelta
from pathlib import Path
os.chdir(Path(__file__).parent)
if not __debug__:raise RuntimeError('Assertions required')
def load(n):
 with open(n+'.csv',encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def near(x,y): assert abs(float(x)-float(y))<.00001,(x,y)
def check(n,b):
 f=Path(n)
 if '--save' in sys.argv and not f.exists():f.write_bytes(b)
 data=f.read_bytes();assert data==b
 print('PASS',n,len(data),hashlib.sha256(data).hexdigest()[:16])
if Path('SHA256SUMS').exists():
 for line in Path('SHA256SUMS').read_text(encoding='utf8').splitlines():
  h,n=line.split('  ',1)
  assert Path(n).resolve().is_relative_to(Path.cwd()) and hashlib.sha256(Path(n).read_bytes()).hexdigest()==h,n
 print('PASS SHA256')
s=load('leverage');t=load('fills');w=load('windows')
def key(r):return tuple(list(r.values())[:6])
g=c.defaultdict(list)
for a in t:g[key(a)].append(a)
assert len(s)==220 and len(t)==15249 and len(w)==382 and len(set(map(key,s)))==220
out=[['杠杆','时段','仓位','单边手续费bp','单边滑点bp','延迟分钟','开始北京时间','截止北京时间','信号数','平仓数','净胜数','净胜率%','无返佣期末U','假设返60%后期末U','假设返65%后期末U','最大回撤%','最低权益U','手续费U','滑点U','资金费U','毛盈亏U','主动止盈数','最低主动止盈净额U','最长连亏','首次余额或数量受限','风险中断','最大月开仓数','保证金中位数U','最低压力余量U']]
for r in s:
 k=key(r);rows=g[k];lev=int(r['leverage']);wins=0;tp=[];net=0
 for a in rows:
  vol=float(a['notional']);m=float(a['margin']);before=float(a['equityBefore'])
  near(m*lev,vol);near(vol,abs(float(a['qty']))*float(a['entryPx']))
  assert m<=(before*.05 if a['sizing']=='equity' else 5)+1e-7
  p=float(a['net']);net+=p;wins+=p>0
  near(float(a['gross'])-float(a['fees'])-float(a['slip'])+float(a['funding']),p)
  near((float(a['exitPx'])-float(a['entryPx']))*float(a['qty'])-float(a['fees'])+float(a['funding']),p)
  assert a['signal']<a['open']<=a['exit']
  if a['why']=='TP':
   assert p>=max(4,.8*m)-1e-7
   tp.append(p)
 near(100+net,r['end']);near(100+net+.65*float(r['fees']),r['endRebate65'])
 assert len(rows)==int(r['closed']) and wins==int(r['wins']) and len(tp)==int(r['tp'])
 if tp:near(min(tp),r['minTake'])
 line=list(r.values())
 line[1]={'full':'6月至12月23日','six':'6至11月','latest15':'最近15天回放','incl24':'6月至12月24日','12':'12月部分'}.get(line[1],line[1]+'月独立')
 line[2]='开仓前权益5%' if line[2]=='equity' else '固定5U对照'
 out.append(line)
def save(n,rows):
 a=io.StringIO()
 csv.writer(a,lineterminator='\r\n').writerows(rows);check(n,('\ufeff'+a.getvalue()).encode('utf8'))
save('杠杆对照.csv',out)
tab=[['杠杆','开始北京','截止北京','平仓数','盈利数','净胜率%','无返佣期末U','假设返60%期末U','假设返65%期末U','回撤%','最低权益U','风险中断','主动止盈数','最低主动止盈净额U']]
for l in ['30','100']:
 a=[r for r in w if r['leverage']==l]
 assert len(a)==len(set(r['start'] for r in a))==191
 for r in a:
  assert datetime.fromisoformat(r['end'])-datetime.fromisoformat(r['start'])==timedelta(days=15)
  assert not r['riskInterruption'] and float(r['low'])<=float(r['balance'])+.000001
  tab.append(list(r.values()))
 print(l,'median',round(statistics.median(float(r['balance']) for r in a),2),'positive',sum(float(r['balance'])>100 for r in a))
save('分日启动15天.csv',tab)
print('PASS 220 scenarios / 15249 closes / 382 windows')
if '--full' in sys.argv:
 for script in ['leverage.mjs','windows.mjs']:
  subprocess.run([shutil.which('node') or 'node',script],check=True)
 print('PASS full offline')
