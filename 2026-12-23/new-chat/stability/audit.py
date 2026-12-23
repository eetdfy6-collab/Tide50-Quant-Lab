from pathlib import Path
import json,statistics,datetime,os,csv,collections,math
p=Path(__file__).resolve().parent
os.chdir(p)
def dt(t):return datetime.datetime.fromtimestamp(t/1000,datetime.timezone(datetime.timedelta(hours=8))).strftime('%Y-%m-%d %H:%M:%S') if t else '—'
def day(t):return dt(t)[5:10]
groups={'fixed':'固定 5 U','dynamic':'动态＋空间过滤'}
variants={'original':'原规则 12 小时','hold24':'24 小时','hold48':'48 小时','breakout':'仅突破','pullback':'仅首次回踩','align':'加 4 小时同向','bar':'双向按 15 分钟保护','minute':'双向按分钟保护'}
costs={'base':'普通','mid':'1.5倍费用','high':'双倍费用','late':'延迟3分钟'}
months=['Jul','Aug','Sep','Oct','Nov']
terms={**{x:str(i+7)+'月' for i,x in enumerate(months)},'full':'7月起连续','old':'8月起连续'}
variants['conditional']='保护已启动且趋势同向才延长'
inputs=[json.loads(Path(g+suffix+'.json').read_text()) for g in groups for suffix in ['','-conditional']]
data=inputs[0];records=sum([i['records'] for i in inputs],[]);r=sum([i['roll'] for i in inputs],[])
index={(x['group'],x['variant'],x['cfg'],x['term']):x for x in records}
def rec(g,v='original',c='base',term='full'):return index[g,v,c,term]
def group(g,v='original',c='base'):return [x for x in r if (x['group'],x['variant'],x['cfg'])==(g,v,c)]
def drop(z,n):return z['pnl']-sum(sorted((v['net'] for v in z['trades'] if v['net']>0),reverse=True)[:n])
def share(z):return z['w']/z['openN'] if z['openN'] else None

for z in r:z['pnl']=z['cash']-100
spec={z['instId'].split('-')[0]+'USDT':z for z in json.loads(Path('spec/okx_public.json').read_text(encoding='utf-8-sig'))['instruments']['data']}
rates={};zero={};start=data['from'];aug=start+31*86400000;sep=aug+31*86400000;cut=sep+30*86400000;deals={}
for s in spec:
 name=s[:-4]
 a=json.loads(Path('inputs/sep-'+name+'.json').read_text());b=json.loads(Path('inputs/main-'+name+'.json').read_text())
 m=json.loads(Path('marks/'+name+'.json').read_text());tape=json.loads(Path('tape/'+name+'.json').read_text())
 m['m']+=json.loads(Path('aug/'+name+'-marks.json').read_text())['m'][480:]
 az=json.loads(Path('aug/'+name+'-tape.json').read_text());tape['deals']+=az['deals'][480:];tape['f']+=[u for u in az['f'] if u[0]>=aug]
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
  u=t['start'];v=t['end'];assert z['lo']<t['bar']<u<=v<=z['hi'] and 60000*z['config'].get('delay',1)<=u-t['bar']<300000
  if 'entryType' in z['config']:assert t['type']==z['config']['entryType']
  assert v-u<=z['config'].get('hrs',12)*3600000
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
  fast=next(t for t in group(z['group'],z['variant'],z['cfg']) if t['lo']==z['lo'])
  for k in ['bottom','cash','dd','w','openN']:near(z[k],fast[k])
assert sum(z['zeroHit'] for z in r+records)==0
for z in records:audit(z)
for z in r:assert z['hi']-z['lo']==30*86400000 and z['bottom']<=z['cash']+1e-7
assert len(r)==146*72 and len(records)==72*7
print('verified',len(records),len(r),sum(z['openN'] for z in records),sum(map(len,zero.values())))
