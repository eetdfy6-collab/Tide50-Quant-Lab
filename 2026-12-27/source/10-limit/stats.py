from pathlib import Path
import csv,io,json,random,statistics as st,sys,os
from collections import defaultdict
from datetime import datetime
os.chdir(Path(__file__).resolve().parent)
if not __debug__: raise RuntimeError("requires assertions")
def read(p):return json.loads(Path(p).read_bytes())
def save(file,b):
 p=Path('results')/file
 if '--check' not in sys.argv and not p.exists():p.write_bytes(b)
 assert p.read_bytes()==b,file
def table(file,rows):
 s=io.StringIO(newline=''); w=csv.DictWriter(s,list(dict.fromkeys(k for r in rows for k in r)))
 w.writeheader()
 for r in rows:w.writerow({k:round(v,8) if type(v)==float else v for k,v in r.items()})
 save(file+'.csv',s.getvalue().encode('utf-8-sig'))
def near(a,b):assert abs(a-b)<1e-7,(a,b)
def mins(a,b):return int((datetime.fromisoformat(a)-datetime.fromisoformat(b)).total_seconds()/60)
def amt(z,k='net'):return sum(r[k] for r in z)
def win(z):return sum(r['net']>0 for r in z)
def special(r):return r['type']=='retest' and r.get('origin')=='fast'
def key(r):return r['g'],r['start'],r['s'],r['signal']
def unique(z):
 d={key(r):r for r in z};assert len(d)==len(z);return d
names=dict(A='原版',F='跳过该类回踩',Y='确认后市价',Z='市价免入场滑点',P='突破位15分钟',S='突破位5分钟',B='中点15分钟',J='中点晚1分钟',D='回踩收盘15分钟',T='突破位触价',W='突破位晚1分钟',H='突破位半仓')
groups=dict(main=['dev','check'],dev=['dev'],check=['check'],early=['may24','june24','july','august','sept','outside','hold'],april24=['april24'],march24=['march24'],recent=['recent'],last=['last'],month=['month'])
ac=[];tr=[];orders=[];refs=rt=tp=0
for label in ['main','month','march24','april24']+groups['early']:
 z=read('runs/'+label+'.json');w=read('runs/delay_'+label+'.json')
 for k,out in [('accounts',ac),('trades',tr),('orders',orders)]:
  if k!='orders' and label not in ['march24','april24']:
   base=lambda rows:[r for r in rows if r['n'][0] in 'AFY']
   assert base(z[k])==base(read('ref/'+label+'.json')[k])
  assert [r for r in z[k] if r['n'][0]=='B']==[r for r in w[k] if r['n'][0]=='B']
  out.extend(z[k])
  for r in w[k]:
   if r['n'][0]=='W':
    r['id']=r['id'].replace('_W','_J');r['n']='J'+r['n'][1:];out.append(r)
 refs+=z['matched'];rt+=z['matchedTrades']
assert len(set(a['id'] for a in ac))==len(ac)==91*24
by=defaultdict(list)
for r in tr:by[r['id']].append(r)
def oid(r):return r['id'],r['s'],r['signal']
posted={oid(r):r for r in orders};assert len(posted)==len(orders)
for r in orders:
 v=r['n'][0];d=r['dir'];tick=r['tick']
 x=(r['market']+r['extreme'])/2 if v in 'BJ' else r['trigger'] if v=='D' else r['extreme']
 assert -1e-8<=d*(x-r['limit'])<tick+1e-8
 assert abs(r['limit']/tick-round(r['limit']/tick))<1e-6
 assert mins(r['expiry'],r['post'])==(5 if v=='S' else 15)
 assert mins(r['post'],r['signal']) in [6,11,16]
 assert r['post']<=r['endAt']<=min(r['end'],r['expiry'])
 if r['status']=='fill':
  assert d*(r['market']-r['limit'])>0 and r['vol']>0
  assert r['firstTouch']<=r['fillMinute']<r['expiry']
  assert r['ticks']>=(0 if v=='T' else 1)-1e-6
  assert mins(r['endAt'],r['fillMinute'])==1 and mins(r['fillMinute'],r['post'])>=(1 if v in 'WJ' else 0)
  assert len([a for a in by[r['id']] if oid(a)==oid(r) and special(a)])==1
for a in ac:
 z=by[a['id']];n=a['n'];v=n[0];m=2 if n.endswith('2') else 1
 assert win(z)==a['win'] and len(z)==a['count']
 for k in ['net','fee','slip','fund']:near(amt(z,k),a[k])
 near(a['eq'],100+a['net']);near(a['reb'],a['eq']+.65*a['fee'])
 last={}
 for r in sorted(z,key=lambda i:i['entry']):
  q=r['q'];d=r['d'];s=r['s'];assert q*d>0
  assert a['start']<r['signal']<r['entry']<r['exit']<=a['end']
  assert last.get(s,a['start'])<=r['entry'];last[s]=r['exit']
  if special(r) and v in 'PSBJDTWH':
   w=posted[oid(r)]
   assert w['status']=='fill' and w['limit']==r['entryPrice']==r['entryRaw'] and w['fillMinute']==r['entry']
   near(w['eqPost'],r['eq']);near(w['margin'],r['margin'])
  elif special(r) and v=='Z':near(r['entryRaw'],r['entryPrice'])
  else:near(r['entryRaw']*(1+d*.0006*m),r['entryPrice'])
  near(r['exitRaw']*(1-d*.0006*m),r['exitPrice'])
  near(.0005*m*abs(q)*(r['entryPrice']+r['exitPrice']),r['fee'])
  near(r['gross']-r['fee']-r['slip']+r['fund'],r['net'])
  near(q*(r['exitPrice']-r['entryPrice'])-r['fee']+r['fund'],r['net'])
  near(r['margin'],abs(q)*r['entryPrice']/100)
  assert r['margin']<=.05*r['eq']+1e-7
  near(r['goal'],max(.8*r['margin'],4))
  if r['why']=='主动止盈':
   assert r['net']>=r['goal']-1e-7;tp+=1
print('PASS',len(ac),'accounts',len(tr),'trades',len(orders),'orders',tp,'TP floors')
print('PASS',refs,'reference accounts',rt,'reference trades')
def sel(z,g,n):return [r for r in z if r['g'] in groups[g] and r['n']==n]
paths=list(csv.DictReader(open('audit/17笔限价路径.csv',encoding='utf-8-sig')))
assert len(paths)==len(sel(orders,'main','P'))==17
for p in paths:
 o,=[r for r in sel(orders,'main','P') if (p['s'],p['signal'])==(r['s'],r['signal'])]
 near(float(p['limit']),o['limit']);assert p['crossTime']==o.get('fillMinute','')
print('PASS 17 independent order paths')
