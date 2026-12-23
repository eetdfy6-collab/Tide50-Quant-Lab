from pathlib import Path
import json,statistics,datetime,os,csv,collections,math
p=Path(__file__).resolve().parent
os.chdir(p)
def dt(t):return datetime.datetime.fromtimestamp(t/1000,datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S') if t else '—'
def day(t):return dt(t)[5:10]
data=json.loads(Path('tests.json').read_text());r=data['roll'];records=data['records']
plans={'base':'原仓位','level':'原仓位＋旧空间','budget':'动态仓位','levelBudget':'动态＋旧空间','roomBudget':'动态＋新空间','half':'减半预算','roomHalf':'减半＋新空间'}
costs={'normal':'普通','double':'双倍','surprise':'突发双倍','bad':'双倍＋不利成交'}
terms={'full':'8月至12月连续','old':'9月至12月连续','Aug':'8月验证','Sep':'9月','Oct':'10月','Nov':'11月','worst':'最差期末30天','low':'最低权益30天','last':'最近30天'}
def group(s,c='normal'):return [a for a in r if a['strategy']==s and a['cfg']==c]
def rec(s,c='normal',term='full'):return next(a for a in records if a['strategy']==s and a['cfg']==c and a['term']==term)
spec={z['instId'].split('-')[0]+'USDT':z for z in json.loads(Path('spec/okx_public.json').read_text(encoding='utf-8-sig'))['instruments']['data']}
rates={};zero={};start=data['from'];sep=start+31*86400000;cut=sep+30*86400000;deals={}
for s in spec:
 name=s[:-4]
 a=json.loads(Path('inputs/sep-'+name+'.json').read_text());b=json.loads(Path('inputs/main-'+name+'.json').read_text())
 m=json.loads(Path('marks/'+name+'.json').read_text());tape=json.loads(Path('tape/'+name+'.json').read_text())
 raw=m['m']+a['m'][480:]+b['m']; dates=tape['f']+[u for u in a['f'] if u[0]>=sep]+b['f']
 assert all(z[0]-u[0]==28800000 for u,z in zip(dates,dates[1:]))
 rates[s]={t:rv*raw[(t-start)//60000+479][3] for t,rv in dates if t>=start}
 deals[s]=tape['deals'][480:]+a['deals'][480:]+[u[1:] for u in json.loads(Path('prior/'+name+'.json').read_text())]
 zero[s]={start+i*60000 for i,u in enumerate(deals[s]) if not u[4]}
 assert len(deals[s])==(data['to']-start)//60000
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
 if z['term'] in ('Sep','Nov','worst','low'):
  fast=next(t for t in group(z['strategy'],z['cfg']) if t['lo']==z['lo'])
  for k in ['bottom','cash','dd','w','openN','shock']:near(z[k],fast[k])
assert sum(z['zeroHit'] for z in r+records)==0
for z in records:audit(z)
for z in r:assert z['hi']-z['lo']==30*86400000 and z['bottom']<=z['cash']+1e-7
assert len(r)==115*26 and len(records)==26*9
print('verified',len(records),len(r),sum(z['openN'] for z in records),sum(map(len,zero.values())))
