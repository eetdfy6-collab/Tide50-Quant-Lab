from pathlib import Path
import sys
s=Path('fade/audit.py').read_text('utf8')
exec(compile(s[:s.index('records=[];')],'fade/audit.py','exec'))
out=Path('range27')
cands=[];records=[];private=[];same=Counter()
def test_group(z,g,lo,hi):
 cand={(r['s'],idx(r['t'])):r for r in z['candidates']if r['g']==g and lo<=idx(r['t'])<hi}
 actual={}
 for sym,(m,v,f,wh) in bars.items():
  small=m[lo:hi].reshape(-1,15,4)
  lows=small[:,:,2].min(axis=1);highs=small[:,:,1].max(axis=1);closes=small[:,-1,3]
  for j in range(96,len(small)-1):
   h=highs[j-96:j].max();l=lows[j-96:j].min();mid=(h+l)/2;c=closes[j]
   if lows[j]<l and highs[j]<=h and l<c<mid:di=1
   elif highs[j]>h and lows[j]>=l and mid<c<h:di=-1
   else:continue
   i=lo+(j+1)*15
   seq=np.r_[small[j-96,0,0],closes[j-93:j:4]]
   delta=np.abs(np.diff(seq)).sum()
   er=abs(seq[-1]-seq[0])/delta if delta else 0
   turns=np.count_nonzero(np.diff(seq>=mid))
   atr=(np.maximum(highs[j-13:j+1],closes[j-14:j])-np.minimum(lows[j-13:j+1],closes[j-14:j])).mean()
   r=cand.pop((sym,i))
   for k,a in dict(edge=l if di>0 else h,mid=mid,H=h,L=l,low=lows[j],high=highs[j],close=c,atr=atr,er=er,turn=turns,dir=di).items():near(r[k],a)
   assert r['range']==bool(er<=.25 and turns>=2)
   actual[(sym,i)]=r
 assert not cand
 return actual
def fixed(r,hi):
 i=idx(r['t'])+1;m,v,f,wh=bars[r['s']];d=r['dir']
 if i+360>=hi:return
 a=v[i,0];px=m[i,0]
 if not(d*(px-r['edge'])>0 and d*(r['mid']-px)>0 and abs(px/r['close']-1)<=.005):return
 entry=a*(1+d*.0006);q=d*500/entry
 raw=r['low']-.25*r['atr']if d>0 else r['high']+.25*r['atr']
 if d*(entry-raw)/entry>.012:return
 def gain(j):
  last=v[j,0]*(1-d*.0006)
  return q*(last-entry)-abs(q)*.0005*(last+entry)-sum(q*f[k]*m[k-1,3]for k in range(i-i%480+480,j+1,480))
 t=r['mid']*(1-d*.0006)
 room=q*(t-entry)-abs(q)*.0005*(t+entry)
 u=360+i
 return dict(段=r['g'],币=r['s'],方向=d,信号=r['t'],分类='震荡' if r['range']else '其他',效率=r['er'],次数=r['turn'],空间=room,可达标=int(room>=4),三小时方向=int(d*(m[i+180,0]-px)>0),三小时净额=gain(i+180),六小时净额=gain(u),六小时回中线=int(np.any(d*(m[i+1:u+1,0]-r['mid'])>=0)))
def exits(r,b,hi,rule):
 t=idx(r['signal']);i=idx(r['entry']);j=idx(r['exit']);d=r['d'];m,v,f,_=bars[r['s']]
 assert r['type']=='range'and d==b['dir'] and i==t+(2 if r['n'].startswith('LGD')else 1)
 assert d*(m[i,0]-b['edge'])>0 and d*(b['mid']-m[i,0])>0
 entry=r['entryPrice'];px=b['low']-.25*b['atr'] if d>0 else b['high']+.25*b['atr']
 lim=min(px,entry*.996)if d>0 else max(px,entry*1.004)
 stop=(math.ceil(lim/rule['tick'])if d>0 else math.floor(lim/rule['tick']))*rule['tick']
 near(stop,r['stop']);near(b['mid'],r['take'])
 q=r['q'];mult=2 if r['n'].endswith('2') else 1;slip=mult*.0006;fee=mult*.0005
 def gain(price,carry=0):
  x=price*(1-d*slip)
  return q*(x-entry)-abs(q)*(x+entry)*fee+carry
 assert gain(b['mid'])>=r['goal']-1e-7 and d*(entry-stop)/entry<=.012+1e-8
 fund=0
 for u in range(i+1,min(j+1,hi)):
  if u%480==0:fund-=q*f[u]*m[u-1,3]
  breach=d*(m[u-1,2 if d>0 else 1]-stop)<=0 or d*(m[u,0]-stop)<=0
  win=d*(m[u,0]-b['mid'])>=0 and gain(v[u,0],fund)>=r['goal']
  why='止损'if breach else '主动止盈' if win else '震荡超时' if u-i>=360 else None
  if why:assert u==j and why==r['why'],(r,why,u);return
 assert j==hi
for tag in (['winter']if winter else ['recent','carry','years','y23','y24']):
 z=read(out/'out'/(tag+'.json'));b=read(Path('fade/skip')/(tag+'.json'))
 scopes={i['g']for i in z['accounts']}
 for k in ['accounts','trades']:
  u=[r for r in b[k] if r['n']in ('LG','LG2')and r['g']in scopes]
  assert u==[r for r in z[k] if r['n']in ('LG','LG2')]
  same[k]+=len(u)
 by=defaultdict(list)
 for r in z['trades']:by[r['id']].append(r)
 for j in [a for a in z['accounts'] if a['n']=='LG']:
  lo=idx(j['start']);hi=idx(j['end']);g=j['g']
  actual=test_group(z,g,lo,hi)
  for c in actual.values():
   row=fixed(c,hi)
   if row:private.append(row)
  observed={(r['n'],r['s'],idx(r['signal'])):r for r in z['records']if r['g']==g and lo<=idx(r['signal'])<hi and r['why']=='管理持仓'}
  for a in z['accounts']:
   if a['start']!=j['start']or a['end']!=j['end']or a['g']!=g:continue
   n=a['n'];tx=by[a['id']]
   check(a,tx)
   assert a['held']+a['dual']==sum(idx(r['exit'])-idx(r['entry']) for r in tx)
   for r in tx:
    rule=z['rules'][r['s']];step=rule['step']
    near(abs(r['q']),step*math.floor(5*r['eq']/(r['entryPrice']*step)+1e-10))
    near(r['goal'],max(4,.8*r['margin']))
    if r['type']=='range':
     key=r['s'],idx(r['signal'])
     obs=observed.pop((n,*key));assert obs['at']==r['entry']
     c=actual[key]
     assert n[2]in ('BMRD'if c['range']else 'BN')
     exits(r,c,hi,rule)
    else:assert not n.startswith('LGR')
   if g=='carry':month_curve(a,tx)
   ac.append(a);tr.extend(tx)
  assert not observed
 cands.extend(z['candidates']);records.extend(z['records'])
 print('PASS audit',tag,len(z['accounts']),len(z['trades']),len(z['candidates']),flush=True)
prefix='另段'if winter else ''
for k,b in [('账户',ac),('交易',tr),('候选',cands),('处理',records),('定时观察',private),('连续月末',monthly)]:
 if b:export(prefix+k,b)
print('PASS exact baselines',dict(same),'portfolios',len(ac),'trades',len(tr),'candidates',len(cands))
