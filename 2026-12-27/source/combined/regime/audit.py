from pathlib import Path
import sys
src=Path('peer/audit.py').read_text('utf8')
exec(compile(src[:src.index('def validate(')],'peer/audit.py','exec'))
out=Path('regime');winter='--winter' in sys.argv;stress='--stress' in sys.argv
if winter:
 start=tick('2022-08-08')-480;end=tick('2022-10-07')
 for s in bars:
  z=read(out/(s[:3]+'.json'));assert z['start']//60000==start and z['end']//60000==end
  bars[s]=(np.array(z['m']),np.array(z['deals'])[:,:4],{t//60000-start:v for t,v in z['f']},{480-6000+60*j:r for j,r in enumerate(z['warm'])})
 off={s:set() for s in bars}
empty=defaultdict(set)
if winter:
 for s,k,why in read(out/'warm.json')['flags']:
  if why=='zero':empty[s+'USDT'].add(k//60000-start)
else:
 for s in bars:
  z=read(Path('room/jan',s[:3]+'.json'));empty[s]={z['start']//60000-start+i for i,r in enumerate(z['deals']) if r[4]==0}
@lru_cache(None)
def candles(s,h):
 m=bars[s][0];warm=bars[s][3];assert h%60==0
 if h>=97*60 and np.isfinite(m[h-97*60:h,0]).all():
  a=m[h-97*60:h].reshape((97,60,4))
  return np.column_stack([a[:,0,0],a[:,:,1].max(axis=1),a[:,:,2].min(axis=1),a[:,-1,3]])
 def row(j):
  if j<0 or not np.isfinite(m[j,0]):return warm[j]
  return [m[j,0],m[j:j+60,1].max(),m[j:j+60,2].min(),m[j+59,3]]
 return np.array([row(j) for j in range(h-97*60,h,60)])
@lru_cache(None)
def measure2(s,h,w):
 btc,eth=[candles(k,h) for k in ['BTCUSDT','ETHUSDT']]
 def side(y,t):return int(np.sign(y[-1,3]-y[-1-t,3]))
 def both(t):return side(btc,t) if side(btc,t)==side(eth,t) else 0
 r=btc if s=='BTCUSDT' else eth
 price=r[-25:,3];dist=np.abs(np.diff(price)).sum()
 v=r[-4*w:].reshape(4,w,4)
 amp=(v[:,:,1].max(axis=1)-v[:,:,2].min(axis=1))/v[:,0,0]
 return [both(24),both(72),both(96),side(r,24),abs(price[-1]-price[0])/dist if dist else 0,amp[-1],np.median(amp[:3])]
def audit(i):
 v=i['n'][0];d=i['dir'];t=idx(i['signal']);j=idx(i['when']);assert j>t
 h=t//60*60-60*int(stress and v=='K')
 assert on(h)==i['h']
 features=measure2(i['s'],h,{'R':12,'S':18}.get(v,24))
 for k,x in zip('d24 d72 d96 self eff current median'.split(),features):near(i[k],x)
 a,b,c,own,eff,current,median=features
 ok=current>=median
 if stress:
  allow={'U':True,'P':ok and b!=-d,'A':ok and a!=-d,'L':ok and c!=-d,'K':ok and b!=-d,'R':ok and b!=-d,'S':ok and b!=-d,'F':ok and b==d}
 else:
  allow=dict(B=True,U=True,V=b!=-d,T=b==d,H=a!=-d,L=c!=-d,Q=own==d and eff>=.30,N=ok,P=ok and b!=-d,J=d>0 or b!=1,X=d==1,Z=d==-1)
 assert allow[v]==i['yes']
def direction(r):return '顺势' if r>0 else '逆势' if r<0 else '分化'
def stats_entry(r,i):
 s=r['s'];q=r['q'];d=r['d'];v=r['n'][0]
 t,j,k=map(idx,[r['signal'],r['entry'],r['exit']])
 assert i['kind']==r['type'] and i['dir']==d and i['signal']==r['signal']
 step=.001 if s=='ETHUSDT' else .0001
 near(abs(q),step*math.floor(5*r['eq']/(r['entryPrice']*step)+1e-10));near(r['goal'],max(4,.8*r['margin']));near(r['fixed'],5*r['net']/r['margin'])
 if r['why']=='收回前低':
  assert v!='B' and d==-1 and s=='ETHUSDT' and r['type']=='fast' and k==t+6
  m=bars[s][0];assert min(m[k-2,3],m[k,0])>=m[t-315:t-15,2].min()
 if k==idx(r['end']):k-=1
 r['bad']=j in empty[s] or k in empty[s]
 r['off']=j in off[s] or k in off[s]
 if not winter:assert not r['bad']
 r.update({k:i[k] for k in ['h','d24','d72','d96','self','eff','current','median']})
 r.update(环境={1:'同涨',0:'分化',-1:'同跌'}[i['d72']],方向关系=direction(d*i['d72']),波动='扩张' if i['current']>=i['median'] else '收缩',P准入=int(i['current']>=i['median'] and d*i['d72']>=0),币种方向=s[:3]+('多' if d==1 else '空'))
 r['分类']='多单' if d==1 else {'wait':'BTC等反弹空','fast':'ETH快速空','breakout':'ETH普通空','retest':'ETH回踩空','pullback':'ETH回调空'}[r['type']]
 r['折算毛']=5*r['gross']/r['margin']
counter=Counter();names=['winter'] if winter else ['y23','y24','years','carry','recent','month','next']
for nm in names:
 p=out/('stress' if stress else 'out')/(nm+'.json')
 z=read(p);a0=None
 if stress:a0=read(out/'out'/p.name)
 elif nm not in ['years','winter']:a0=read(Path('reclaim/out',p.name))
 if a0:
  for field in ('accounts','trades'):
   for n in (['U','P','U2','P2'] if stress else ['B','U','B2','U2']):
    expected=[r for r in a0[field] if r['n']==n]
    assert expected==[r for r in z[field] if r['n']==n and (stress or r['g']==nm)]
    counter[field]+=len(expected)
 known={};mapped=defaultdict(list)
 for i in z['decisions']:
  audit(i);logs.append(i)
  if i['yes']:
   key=i['id'],i['s'],i['when'];assert key not in known
   known[key]=i
 for r in z['trades']:
  i=known.pop((r['id'],r['s'],r['entry']));stats_entry(r,i)
  mapped[r['id']].append(r);tr.append(r)
 assert not known
 for a in z['accounts']:
  b=mapped[a['id']]
  check(a,b)
  a.update(实测净胜率=100*a['win']/len(b) if b else None,笔均=a['net']/len(b) if b else None,持仓百分比=100*a['held']/a['samples'],双仓百分比=100*a['dual']/a['samples'],异常成交=sum(i['bad'] for i in b),偏移成交=sum(i['off'] for i in b))
  ac.append(a)
  if a['g']=='carry':month_curve(a,b)
 print('PASS',nm,len(z['accounts']),len(z['trades']),len(z['decisions']),flush=True)
assert len(ac)==len(set(i['id'] for i in ac))
prefix=('留出' if winter else '')+('敏感性' if stress else '')
for n,rs in [('账户',ac),('逐笔',tr),('准入核验',logs),('连续月末',monthly)]:
 if rs:export(prefix+n,rs)
print('PASS audit',prefix or 'main',len(ac),len(tr),len(logs),sum(i['bad'] for i in tr),sum(i['off'] for i in tr),dict(counter))
