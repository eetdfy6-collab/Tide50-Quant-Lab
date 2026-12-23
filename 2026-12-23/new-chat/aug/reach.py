from audit import *
def upper(z,t):
 # Optimistic target reachability ignoring early stops, competing positions and trigger condition.
 s=t['s'];d=t['side'];q=t['notional']/t['entry'];mult=z['config'].get('cost',1);f=.0005*mult;sl=.0006*mult
 end=min(t['start']+43200000,z['hi'])
 cash=0.;hi=-1e9;best=None
 for u in range(t['start'],end,60000):
  if u!=t['start']:cash-=d*q*rates[s].get(u,0.)
  tick=deals[s][(u-start)//60000]
  if not tick[4]:continue
  px=tick[1 if d==1 else 2]*(1-d*sl)
  net=q*d*(px-t['entry'])-q*f*(px+t['entry'])+cash
  if net>hi:hi=net;best=u
 if end<z['hi']:
  cash-=d*q*rates[s].get(end,0.)
  tick=deals[s][(end-start)//60000]
  if tick[4]:
   px=tick[0]*(1-d*sl)
   net=q*d*(px-t['entry'])-q*f*(px+t['entry'])+cash
   if net>hi:hi=net;best=end
 return hi,best
def summ(z):
 t=z['trades'];full=[x for x in t if x['start']+43200000<=z['hi']]
 for x in full:
  x['maxnet'],x['best']=upper(z,x)
 return [len(full),sum(x['maxnet']>=4 for x in full),sum(x['why']=='TP' for x in full),statistics.median(x['needed'] for x in full)*100,statistics.mean(x['margin'] for x in full)]
bounds={}
for z in records:
 if z['term'] in ('Aug','full') and z['cfg']=='normal':
  key=(z['term'],z['strategy']);bounds[key]=summ(z)
  print(*key,*[round(x,2) for x in bounds[key]])
