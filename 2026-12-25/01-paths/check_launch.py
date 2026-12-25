"""Independent checks on all additional 31-day scenarios. Python standard library."""
from pathlib import Path
from datetime import datetime, timedelta
import csv, json, os, math, statistics as st, collections as col
if not __debug__: raise RuntimeError("Use python without -O")
os.chdir(Path(__file__).parent)
def load(s):
 with open(s,encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
old=load('rolling.csv')
a=load('launch.csv')
assert len(a)==4200 and len(old)==1740
def near(x,y):assert abs(float(x)-float(y))<0.00002,(x,y)
def key(r):return r['strategy'],r['mode'],int(r['cost']),r['start']
byid={key(r):r for r in a}
assert len(byid)==len(a) and all(r==byid[key(r)] for r in old)
groups=col.defaultdict(list)
cuts=0;target=0
for r in a:
 start=datetime.fromisoformat(r['start']);end=datetime.fromisoformat(r['end'])
 assert end-start==timedelta(days=31)
 assert int(r['n'])>=int(r['wins65'])>=int(r['wins'])>=0
 if int(r['tp']):assert float(r['minTP'])>=4-1e-7
 if r['breach']:
  assert not r['eq'] and not r['eq60'] and not r['eq65']
  cuts+=1
 else:
  near(float(r['eq'])+float(r['fee'])*.65,r['eq65'])
  near(float(r['eq'])+float(r['fee'])*.6,r['eq60'])
  if int(r['n'])>=40 and 4*int(r['wins'])>=3*int(r['n']):target+=1
  assert float(r['low'])<=min(float(r['eq']),100)+.0001
 groups[key(r)[:3]].append(r)
assert cuts==12 and target==0 and len(groups)==24
dates=[datetime(2026,6,1)+timedelta(days=i) for i in range(175)]
for g in groups.values():assert [datetime.fromisoformat(r['start']) for r in g]==dates
for tag,mid,med65,least,half,profit,cut in [('C0 fixed',82.60,89.61,2.45,33,53,1),('C0 equity',80.84,87.56,25.89,13,25,0),('C0 risk2',98.82,100.18,81.92,0,65,0),('C1 fixed',91.10,97.87,4.63,18,55,1),('C1 risk2',99.45,100.74,88.05,0,80,0),('C3 fixed',99.58,101.58,66.66,0,74,0)]:
 k,m=tag.split()
 g=groups[k,m,1]
 valid=[r for r in g if r['eq']]
 assert len(valid)==175-cut
 assert sum(float(r['low'])<=50 for r in g)==half
 assert sum(float(r['eq'])>100 for r in valid)==profit
 assert round(st.median(float(r['eq']) for r in valid),2)==mid
 assert round(st.median(float(r['eq65']) for r in valid),2)==med65
 assert round(min(float(r['eq']) for r in valid),2)==least
assert len(load('size-compare.csv'))==24
report=Path('潮汐研究报告.html').read_text(encoding='utf8')
embedded=json.loads(report.split('<script type="application/json" id="data">')[1].split('</script>')[0])
assert len(embedded['rows'])==1144 and len(embedded['labels'])==13 and len(embedded['roll'])==24
for (k,m,c),g in groups.items():
 q=embedded['roll'][k.replace('C0','A0')+'_'+m+'_'+str(c)]
 assert len(q)==175
 for row,val in zip(g,q):
  assert row['start'][5:10]==val[0] and row['breach'][:10]==val[6]
  for i,j in enumerate(['eq','eq60','eq65'],1):
   if row[j]:near(row[j],val[i])
   else:assert val[i] is None
assert len(load('各策略场景.csv'))==1144
print('PASS launch 4200 controls 1740 cuts 12 tables 1144')
