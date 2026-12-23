from pathlib import Path
import json,csv,os,math,zipfile,collections,html
p=Path(__file__).resolve().parent if '__file__' in globals() else Path.cwd()
os.chdir(p)
import statistics,datetime
def dt(t):return datetime.datetime.fromtimestamp(t/1000,datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S') if t else '—'
def date(t):return dt(t)[5:10]
data=json.loads(Path('unified.json').read_text());r=data['roll'];records=data['records']
ids=['FXG','PULL','SWEEP','LEVEL','RANK','MIX']
configs=['standard','double','single','single2','reduced','reduced2','badfill','mark']
def group(id='FXG',cfg='standard'):return [x for x in r if x['id']==id and x['cfg']==cfg]
def rec(id='FXG',cfg='standard',term='full'):return next(x for x in records if x['id']==id and x['cfg']==cfg and x['term']==term)
def cols(a):return [a['id'],a.get('term',date(a['lo'])),a['cfg'],a['openN'],a['w'],round(a['w']/a['openN']*100,1),a['pt'],*[round(a[k],2) for k in ('cash','bottom','dd','feeTotal','funding','minHead','shock')],a['entryMonths']]

extra=json.loads(Path('sizing.json').read_text());r+=extra['roll'];records+=extra['records'];configs+=['side','side2','budget','budget2']
spec={z['instId'].split('-')[0]+'USDT':z for z in json.loads(Path('spec/okx_public.json').read_text(encoding='utf-8-sig'))['instruments']['data']}
rates={};zero={};start=data['from'];cut=start+30*86400000
for s in spec:
 name=s[:-4]
 a=json.loads(Path('inputs/sep-'+name+'.json').read_text());b=json.loads(Path('inputs/main-'+name+'.json').read_text())
 raw=a['m']+b['m']; dates=a['f']+b['f']
 assert all(z[0]-u[0]==28800000 for u,z in zip(dates,dates[1:]))
 rates[s]={t:rv*raw[(t-start)//60000+479][3] for t,rv in dates if t>=start}
 zero[s]={start+(i-480)*60000 for i,t in enumerate(a['deals']) if t[4]==0 and i>=480}
 zero[s].update(t[0] for t in json.loads(Path('tape/'+name+'.json').read_text()) if not t[5])
def near(u,v):assert abs(u-v)<0.000001, (u,v)
def audit(z):
 ts=z['trades'];fee=.0005*z['config'].get('cost',1); sl=.0006*z['config'].get('cost',1)
 assert len(ts)==z['openN'] and sum(t['net']>0 for t in ts)==z['w']
 assert z['pt']==sum(t['why']=='TP' for t in ts)
 near(sum(t['net'] for t in ts)+100,z['cash'])
 near(sum(t['fees'] for t in ts),z['feeTotal']);near(sum(t['fund'] for t in ts),z['funding'])
 held={};seen=set()
 for t in sorted(ts,key=lambda t:t['start']):
  s=t['s'];d=t['side'];f=spec[s];q=t['contracts']*float(f['ctVal'])*float(f['ctMult'])*d
  assert t['contracts']+1e-9>=float(f['minSz']) and t['contracts']<=float(f['maxMktSz'])
  near(t['contracts']/float(f['lotSz']),round(t['contracts']/float(f['lotSz'])))
  u=t['start'];v=t['end'];assert z['lo']<t['bar']<u<=v<=z['hi'] and 60000<=u-t['bar']<300000
  assert u not in zero[s] and ((v-int(v==z['hi']))//60000)*60000 not in zero[s]
  assert (t['bar'],d) not in seen;seen.add((t['bar'],d))
  held={k:j for k,j in held.items() if j>u};assert s not in held;held[s]=v
  assert len(held)<=z['config'].get('cap',5)
  near(abs(q)*t['entry'],t['notional']);assert t['margin']<=5.000001
  near(t['margin']*z['config'].get('lever',30),t['notional'])
  fds=sum(-q*r for k,r in rates[s].items() if u<k<=v and k<z['hi'])
  near(t['fund'],fds);near(t['fees'],abs(q)*(t['entry']+t['exit'])*fee)
  near(t['slip'],abs(q)*sl*(t['entry']/(1+sl*d)+t['exit']/(1-sl*d)))
  near(t['net'],q*(t['exit']-t['entry'])+fds-t['fees'])
  if t['why']=='TP':assert t['net']>=4
 if z['term'] in ('Sep','Nov','worst'):
  fast=next(t for t in group(z['id'],z['cfg']) if t['lo']==z['lo'])
  for k in ['bottom','cash','dd','w','openN','shock']:near(z[k],fast[k])
for z in records:audit(z)
for z in r:assert z['hi']-z['lo']==30*86400000 and z['bottom']<=z['cash']+1e-7
assert len(r)==84*42 and len(records)==42*7
print('verified',len(records),len(r),sum(z['openN'] for z in records),sum(map(len,zero.values())))
