"""Match direct breakout signals and resample the recorded daily P&L differences. Offline."""
from pathlib import Path
import csv,io,random,os,hashlib,statistics as st,math,json,sys
os.chdir(Path(__file__).resolve().parent)
def load(n):return list(csv.DictReader(Path(n+'.csv').read_text(encoding='utf-8-sig').splitlines()))
def save(f,rows):
 a=io.StringIO();csv.writer(a,lineterminator='\r\n').writerows(rows)
 p=Path(f+'.csv');b=('\ufeff'+a.getvalue()).encode()
 if '--save' in sys.argv and not p.exists():p.write_bytes(b)
 assert p.read_bytes()==b
 print('PASS',p,len(rows)-1,len(b),hashlib.sha256(b).hexdigest()[:14])
def pct(a,p):
 v=(len(a)-1)*p;n=int(v);return a[n]+(a[min(len(a)-1,n+1)]-a[n])*(v-n)
def block(s,seed=1225,B=10000,k=7):
 # Circular day-block bootstrap. Yields the historical sampling range, never a future return estimate.
 rng=random.Random(seed);n=len(s);d=s+s[:k];chunks=[sum(d[t:t+k]) for t in range(n)]
 vals=sorted(sum(chunks[rng.randrange(n)] for _ in range(n//k))+sum(d[z:z+n%k]) for z in (rng.randrange(n) for _ in range(B)))
 return pct(vals,.025),pct(vals,.975)
pr=[['杠杆','时段','对比','成本倍数','完整日数','只计完整日原净额U','只计完整日新净额U','配对差U','七日区块95%下界U','七日区块95%上界U']]
monthly=[['杠杆','版本','按入场月归属','交易数','净胜数','净胜率%','净损益U','手续费U','滑点U','资金净收U','首次强突破直接单数','首次强突破直接单净额U','主动止盈数','最小主动止盈净额U']]
for lev in (30,100):
 days={};fills={}
 for tag in ('','-v2'):
  prefix='hist'+str(lev)+tag
  days.update(json.loads(Path(prefix+'-days.json').read_text()))
  for r in load(prefix+'-trades'):
   if '_full_' not in r['key'] or not r['key'].endswith('_5_6_1'):continue
   fills.setdefault(r['key'].split('_')[2],[]).append(r)
 for version,g in sorted(fills.items()):
  for mo in range(6,13):
   z=[v for v in g if int(v['entryTime'][5:7])==mo];q=[v for v in z if v['type']=='fast'];tp=[float(v['net']) for v in z if v['why']=='TP']
   wins=sum(float(v['net'])>0 for v in z)
   monthly.append([lev,version,str(mo)+'月'+('至23日10时' if mo==12 else ''),len(z),wins,round(100*wins/len(z),3) if z else '',*[round(sum(float(v[k]) for v in z),6) for k in ['net','fees','slip','funding']],len(q),round(sum(float(v['net']) for v in q),6),len(tp),round(min(tp),6) if tp else ''])
 for period in ('full','six'):
  for alt in ('B','D','H','J'):
   for c in (1,2):
    a,b=[days[f'{lev}_{period}_{ver}_{c*5}_{c*6}_1'] for ver in ['A',alt]]
    dates=sorted(set(a)&set(b))
    if period=='full':dates=[x for x in dates if x<'2026-12-23']
    assert len(dates)==(205 if period=='full' else 183) and len(a)==len(b)
    delta=[b[d]-a[d] for d in dates];lo,hi=block(delta)
    pr.append([lev,period,'A → '+alt,c,len(dates),*[round(v,6) for v in [sum(a[d] for d in dates),sum(b[d] for d in dates),sum(delta),lo,hi]]])
save('按开仓月统计',monthly)
save('七日区块配对',pr)
for z in pr[1:]:
 if z[0]==30 and z[2]=='A → J':print(*z)
