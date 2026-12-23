from replay import *
import random,math
def shufflecheck():
 res=[]
 for name,start,finish in [('前段',0,ix('11-17 00:00')),('后段',ix('11-17 00:00'),len(D['BTC']))]:
  X=[x for x in S if start<=x['i']<finish]
  N=len(X);rng=random.Random(20261223)
  offsets=[x['mid']/x['before']-1 for x in X]
  sims=[]
  for j,x in enumerate(X):
   row=[]
   for k,pct in enumerate(offsets):
    px=round(x['before']*(1+pct),1);change=px-x['mid']
    z=sim(dict(x,mid=px,sl=x['sl']+change,near=x['near']+change))
    row.append(z)
    if k==j: assert abs(z['net']-sim(x)['net'])<.00001
   sims.append(row)
  def measure(perm):
   L=[sims[j][k]for j,k in enumerate(perm)]
   return sum(t['net'] for t in L),sum(t['u']!=None for t in L),account(L)['balance']-100
  # Random allocation is a diagnostic on prices already studied, not an out-of-sample strategy.
  def fast(perm):
   L=sorted([sims[j][k]for j,k in enumerate(perm) if sims[j][k]['u'] is not None],key=lambda t:(t['u'],t['post']))
   left=-1;res=0
   for z in L:
    if z['u']<=left or res+100<5+z['openfee']+.3:continue
    res+=z['net'];left=z['v']
   return sum(t['net'] for t in L),len(L),res
  ref=measure(range(N));draws=[]
  for n in range(10000):
   perm=rng.sample(range(N),N);v=fast(perm)
   if n<8:assert all(abs(a-b)<1e-7 for a,b in zip(measure(perm),v))
   draws.append(v)
  for m,desc in ((0,'独立计划净额'),(2,'分段单账户净额')):
   vals=sorted(t[m] for t in draws)
   res.append([name,desc,N,ref[1],ref[m],median(vals),vals[499],vals[9499],sum(v>=ref[m]-1e-7 for v in vals)/10000])
 return res
if __name__=='__main__':print(shufflecheck())