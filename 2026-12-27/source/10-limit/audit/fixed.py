"""Independent path check for 17 fixed Y signals. Python stdlib. No trading or networking."""
from pathlib import Path
from datetime import datetime,timedelta,timezone
from decimal import Decimal as D, ROUND_FLOOR, ROUND_CEILING
from statistics import mean,median
from hashlib import sha256
import io,csv,json,sys,argparse
if not __debug__:raise RuntimeError("assertions required")
here=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--source',type=Path,default=here.parent)
parser.add_argument('--check',action='store_true')
args=parser.parse_args()
root=args.source.resolve()
base=root/'prior'
wave=base/'archive/prior/base/prior/frozen/base/archive/frozen/core/inputs/wave100'
def load(file):return json.loads(file.read_bytes())
def dec(x):return D(str(x))
def grid(x,tick,up):return (dec(x)/tick).to_integral_value(rounding=ROUND_CEILING if up else ROUND_FLOOR)*tick
def when(t):return datetime.fromisoformat(t).replace(tzinfo=timezone(timedelta(hours=8)))
def ms(t):return int(when(t).timestamp()*1000)
def text(t):return datetime.fromtimestamp(t/1000,tz=timezone(timedelta(hours=8))).strftime('%Y-%m-%d %H:%M')
def keyed(r):return r['id'],r['s'],r['signal']
def near(x,y):assert abs(x-y)<1e-7,(x,y)
M=60000
ledger=root/'ref/main.json'
if root!=here.parent:ledger=root/'runs/main.json'
data=load(ledger)
orders=sorted([r for r in data['trades'] if r['g'] in ['dev','check'] and r['n']=='Y' and r['type']=='retest' and r.get('origin')=='fast'],key=lambda r:r['entry'])
events={keyed(r):r for r in data['delayed'] if r['g'] in ['dev','check'] and r['n']=='Y' and r['reason']=='fill'}
quality={(r['g'],r['k']):r for r in data['quality']}
assert len(orders)==len(events)==17 and len(set(map(keyed,orders)))==17
meta={r['instId'][:3]:r for r in load(wave/'spec/okx_public.json')['instruments']['data'] if r['instId'] in ['ETH-USDT-SWAP','BTC-USDT-SWAP']}
# Extract only the short event windows. Direct JSON readers, independent of upstream JS.
def path_slice(coin,t):
 if t>=ms('2026-10-01 00:00'):
  origin=ms('2026-10-01 00:00')
  marks=load(wave/('inputs/main-'+coin+'.json'))['m']
  tape=load(wave/'prior'/(coin+'.json'))
  assert len(marks)==len(tape)
  rows={}
  for j in range(-35,76):
   start=t+j*M;idx=(start-origin)//M
   assert idx>=0 and tape[idx][0]==start
   rows[j]=(marks[idx],tape[idx][1:])
  return rows
 if t>=ms('2026-09-01 00:00'):
  z=load(wave/('inputs/sep-'+coin+'.json'))
  origin=ms('2026-09-01 00:00')-480*M
 else:
  options=[]
  for f in base.rglob(coin+'.json'):
   if wave in f.parents:continue
   with f.open('rb') as a:h=a.read(100).decode('ascii')
   if not h.startswith('{"start":'):continue
   span=json.loads(h.split(',"',2)[0]+',"'+h.split(',"',2)[1]+'}')
   if span['start']<=t-35*M and span['end']>t+75*M:options.append(f)
  assert len(options)==1,(t,options)
  z=load(options[0]);origin=z['start']
  assert len(z['m'])*M==z['end']-origin and len(z['m'])==len(z['deals'])
 i=(t-origin)//M
 assert i>=35 and i+75<len(z['m'])
 return {j:(z['m'][i+j],z['deals'][i+j]) for j in range(-35,76)}
results=[]
for o in orders:
 e=events[keyed(o)];q=quality[o['g'],o['k']];coin=o['s'][:3];d=o['d'];t=ms(o['entry'])
 a=path_slice(coin,t)
 tick=D(meta[coin]['tickSz'])
 unit=D(meta[coin]['ctMult'])*D(meta[coin]['ctVal'])
 step=D(meta[coin]['lotSz'])
 limit=grid(e['level'],tick,d<0)
 contracts=grid(D(5)*dec(o['eq'])/(limit*unit),step,False)
 assert contracts>0
 assert e['at']==o['entry'] and e['dir']==d
 assert dec(e['level'])==dec(q['extreme'])
 prev=(ms(o['signal'])-t)//M
 assert prev in [-16,-11,-6]
 assert max(d*a[j][0][1 if d==1 else 2] for j in range(prev-15,prev))==d*e['level']
 near(a[0][1][0],o['entryRaw']);near(a[0][0][0],e['px']);near(a[-2][0][3],e['close'])
 near(o['entryPrice'],o['entryRaw']*(1+d*.0006))
 for j,(mark,deals) in a.items():
  assert len(mark)==4 and len(deals)==5 and deals[4]>=0
  for b in [mark,deals]:assert 0<b[2]<=min(b[0],b[3])<=max(b[0],b[3])<=b[1]
  for price in deals[:4]:assert dec(price)%tick==0
 post=d*(dec(o['entryRaw'])-limit)>0
 ratio=min(D('.02'),max(D('.008'),D(2)*dec(q['atr'])/dec(e['close'])))
 stop=grid(limit*(1-d*ratio),tick,d>0)
 adverse=2 if d>0 else 1
 out=dict(g=o['g'],s=o['s'],d=d,signal=o['signal'],entry=o['entry'],netY=o['net'],entryY=o['entryPrice'],rawY=o['entryRaw'],level=e['level'],tick=tick,limit=limit,contracts=contracts,stop=stop,canPost=post)
 for tag,depth in [('cross',1),('touch',0)]:
  j=next((i for i in range(15) if post and a[i][1][4]>0 and d*(limit-dec(a[i][1][adverse]))>=depth*tick),None)
  out[tag+'Time']=text(t+j*M) if j is not None else None
  out[tag+'Minute']=j
  if j is None:continue
  out[tag+'Stop']=d*(dec(a[j][0][adverse])-stop)<=0
  if tag!='cross':continue
  out['crossTapeStop']=d*(dec(a[j][1][adverse])-stop)<=0
  out['minuteLots']=a[j][1][4]
  out['orderPctOfMinute']=100*float(contracts)/out['minuteLots']
  out['priceBps']=d*(o['entryRaw']-float(limit))/o['entryRaw']*10000
  out['versusYBps']=d*(o['entryPrice']-float(limit))/o['entryPrice']*10000
  out['closeVsOrderBps']=d*(a[j][1][3]/float(limit)-1)*10000
  for h in [5,15,60]:
   out[f'move{h}']=d*(a[j+h][1][3]/a[j][1][3]-1)*10000
   out[f'mark{h}']=d*(a[j+h][0][3]/a[j][0][3]-1)*10000
   out[f'vsLimit{h}']=d*(a[j+h][1][3]/float(limit)-1)*10000
 results.append(out)
f=io.StringIO(newline='');w=csv.writer(f)
keys=list(dict.fromkeys(k for r in results for k in r))
w.writerow(keys)
for r in results:w.writerow([round(r[k],9) if type(r.get(k))==float else r.get(k) for k in keys])
p=here/'17笔限价路径.csv';b=f.getvalue().encode('utf-8-sig')
if not args.check and not p.exists():p.write_bytes(b)
assert p.read_bytes()==b
print('PASS',p.name,len(b),sha256(b).hexdigest())
print('ledger',sha256(ledger.read_bytes()).hexdigest())
for r in results:print(*(round(r[k],2) if type(r.get(k))==float else r.get(k) for k in ['entry','s','d','netY','limit','canPost','touchMinute','crossMinute','crossStop','priceBps','move5','move15','move60']))
for g in ['dev','check','all']:
 rows=[r for r in results if r['g']==g or g=='all']
 hits=[r for r in rows if r['crossTime']]
 missed=[r for r in rows if not r['crossTime']]
 print(g,'posted',sum(r['canPost'] for r in rows),'touched',sum(r['touchTime']!=None for r in rows),'cross',len(hits),'same stop',sum(r['crossStop'] for r in hits),'max pct',max(r['orderPctOfMinute'] for r in hits))
 for label,z in [('hits',hits),('missed',missed)]:
  print(g,label,len(z),'wins',sum(r['netY']>0 for r in z),'gain',sum(max(0,r['netY']) for r in z),'loss',sum(min(0,r['netY']) for r in z),'net',sum(r['netY'] for r in z))
 for k in ['crossMinute','priceBps','versusYBps','closeVsOrderBps','move5','move15','move60','mark5','mark15','mark60','vsLimit5','vsLimit15','vsLimit60']:
  v=[r[k] for r in hits]
  print(g,k,'mean',round(mean(v),3),'median',round(median(v),3),'negative',sum(x<0 for x in v))
