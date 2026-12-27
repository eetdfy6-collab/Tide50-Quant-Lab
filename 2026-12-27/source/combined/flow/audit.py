from lib import *
from book import reconcile
from functools import lru_cache
def inspect(r):
 t=idx(r['entry']);u=idx(r['exit']);hi=idx(r['end']);qty=r['q']
 cost=2 if r['n'].endswith('2') else 1;fee=.0005*cost;sl=.0006*cost
 y=np.copy(V[t+1:u+1,0])
 if u==hi:y[-1]=V[u-1,3]
 f=np.zeros(u-t)
 for k in range(t-t%480+480,u+1,480):f[k-t-1]-=qty*F[k]*M[k-1,3]
 pnl=qty*((y*(1-sl))*(1-fee)-r['entryPrice']*(1+fee))+np.cumsum(f)
 near(pnl[-1],r['net'])
 goal=max(.8*r['margin'],4);near(goal,r['goal'])
 rec=dict(duration=u-t,peak=float(pnl.max()),trough=float(pnl.min()),green=bool(pnl.max()>0),hit=bool(pnl.max()>=goal),peakMin=int(pnl.argmax())+1)
 for span in [15,60]:
  cond=u>t+span and pnl[span-1]<0
  rec['at'+str(span)]=float(pnl[span-1]) if u>t+span else None
  rec['cut'+str(span)]=float(pnl[span-1]) if cond else r['net']
  rec['trigger'+str(span)]=bool(cond)
 if r['n'][0] in 'RS':
  neg=len(pnl)>=61 and max(pnl[59],pnl[60])<0
  if r['why']=='一小时亏损复核':assert neg and u-t==61
  if neg:assert u-t==61
 else:assert r['why']!='一小时亏损复核'
 return rec
def counter(i):
 return '主区间' if i['g']=='month' else '新增留出' if i['g']=='early' else i['start'][:4]
def sim(z,micro,tape,verbose,exits=False):
 bt=defaultdict(list)
 for r in z['trades']:bt[r['id']].append(r)
 shots=index([r for r in z['trades'] if r['type']=='tap'],lambda x:(x['id'],x['setup']))
 logs=index(z['attempts'],lambda x:(x['id'],x['at']))
 events=index(z['trials'],lambda x:x['at'])
 got=set();gates=set();fills=set();stats=Counter()
 for a in z['accounts']:
  check(a,bt[a['id']]);near(a['eq']+.65*a['fee'],a['reb'])
  assert sum(idx(r['exit'])-idx(r['entry']) for r in bt[a['id']])==a['held']+a['dual']
  if a['n']!=('E' if exits else 'D'):continue
  limit=idx(a['end']);lo=idx(a['start'])
  for t,first,e,atr,formed,k,dep,prior,active,_ in sequence(lo,limit):
   if k!=2 or not active:continue
   key=on(t+5);i=events[key];j=t+6;c=M[t+4,3];px=M[j,0]
   assert key not in got and idx(i['first'])==first+5 and idx(i['formed'])==formed
   got.add(key)
   vol=float(volume[t:t+5].sum());med=float(np.median(volume[t-100:t].reshape(20,5).sum(axis=1)))
   R=vol/med;P=(c-M[t-1,3])/atr
   for x,y in [(e,'edge'),(atr,'atr'),(c,'close'),(vol,'vol'),(med,'med'),(R,'R'),(P,'P'),(P/R,'eff')]:near(i[y],x)
   wk='E'
   if not micro:
    if R>=1:wk+='J'
    if P>=.25:wk+='G'
    if R>=1 and P>=.25:wk+='C'
    if R>=1:wk+='V' if P/R>=.25 else 'W'
   elif (b:=tape.get(str(tick(key)*60000))):
    near(b['buy']+b['sell'],vol);near(b['buy']/vol,i['buy'])
    delta=b['buy']-b['sell']
    wk+='OA' if delta>0 and P<.25 else 'OF'
    if delta<0 and P>=0:wk+='B'
    if delta>0 and P>=.25:wk+='T'
    if delta>=0 and P>=0:wk+='K'
   if exits:wk+='R'+('S' if 'V' in wk else '')
   assert wk==i['arms']
   price=e-atr/4<=px<=e+atr/4
   if not micro and not exits:
    ev[key]={**i,'px':px,'within':bool(price and px-c<=.5*atr and abs(px/c-1)<=.005),'net60':fixed(j,limit),'path':label(j,limit,px,atr),'set':counter(i)}
   elif micro:
    row=ev[key];row['micro']=wk;row['buyShare']=i['buy']
    if i['buy'] is not None:row.update(tape[str(tick(key)*60000)])
   for n in (''.join(k for k in wk if k in 'EVRS') if exits else wk):
    for suffix in ('','2'):
     nm=n+suffix;lkey=(a['id'][:-1]+nm,key);gates.add(lkey)
     l=logs[lkey];assert idx(l['t'])==j and l['priceOK']==price
     near(l['px'],px)
     ok=not l['busy'] and ev[key]['within']
     filled=l['outcome']=='管理持仓'
     assert filled==(lkey in shots) and (filled==ok or (ok and l['outcome']=='可用余额或数量受限')),l
     ev[key][nm+'状态']=l['outcome']
     if filled:
      r=shots[lkey];fills.add(lkey)
      assert idx(r['entry'])==j and idx(r['signal'])==j-1 and r['d']==1 and r['s']=='BTCUSDT'
      ev[key][nm+'净额']=r['net']
      d=min(.02,max(.008,2*atr/c))
      assert abs(r['stop']-r['entryPrice']*(1-d))<=.100001 and abs(r['take']-r['entryPrice']*(1+2*d))<=.100001
 assert got==set(events) and gates==set(logs) and fills==set(shots)
 for r in z['trades']:
  if r['s']=='ETHUSDT' and (idx(r['entry']) in offs or idx(r['exit']) in offs):stats['offset']+=1
  if r['d']==1 and r['s']=='BTCUSDT' and r['type'] in ('breakout','fast'):assert r['n'][0]=='H'
 if verbose:print('PASS',len(z['accounts']),len(z['trades']),len(events),len(gates),stats,flush=True)
 return stats
ev={};ac=[];tr=[];att=[];stats=Counter()
files=sorted((out/'out').glob('*.json'))
if '--month' in sys.argv:files=[out/'out/month.json']
for f in files:
 z=read(f);stats+=sim(z,False,None,True)
 if f.stem!='early':
  base=read('waves/out/'+f.name)
  for k in ['accounts','trades','attempts']:
   act=lambda z:[i for i in z[k] if i['n'][0] in 'DHE']
   assert act(z)==act(base)
   stats['matched'+k]+=len(act(z))
 ac+=z['accounts'];tr+=z['trades'];att+=z['attempts']
 if '--noexit' not in sys.argv:
  alt=read(out/'exits'/f.name)
  stats+=sim(alt,False,None,False,True)
  for k,arr in [('accounts',ac),('trades',tr),('attempts',att)]:
   ref=lambda z:[i for i in z[k] if i['n'][0] in 'EV']
   assert ref(z)==ref(alt)
   arr.extend(i for i in alt[k] if i['n'][0] in 'RS')
if '--base' not in sys.argv:
 book=reconcile(True);micro=read(out/'micro.json')
 stats+=sim(micro,True,book,True)
 for k,target in [('accounts',ac),('trades',tr),('attempts',att)]:
  shared=lambda z:[i for i in z if i['g']=='month' and i['n'][0] in 'DE']
  assert shared(micro[k])==shared(target)
  target.extend(i for i in micro[k] if i['n'][0] not in 'DE')
 assert len(ev)==384+len(read(out/'out/early.json')['trials']) and len(files)==16
 assert len(ac)==(23+24+16+4)*20+23*12
assert len(set(i['id'] for i in ac))==len(ac)
for coin in ['BTC','ETH']:
 raw=read(out/'march'/(coin+'.json'))
 zero={on(raw['start']//60000-start+j) for j,x in enumerate(raw['deals']) if x[4]==0}
 assert not any((r['entry'] in zero or r['exit'] in zero) for r in tr if r['s']==coin+'USDT' and r['g']=='early')
 print('PASS zero volume',coin,len(zero),'no fill')
assert stats['offset']==0
entries=[]
for r in tr:
 if r['type']=='tap':
  i=ev[r['signal']];entries.append(dict(**r,**inspect(r),**{k:i.get(k) for k in ['R','P','eff','arms','micro','buyShare','set','atr','edge','net60','path']}))
print('PASS independent',len(ac),len(tr),len(ev),len(att),len(entries),dict(stats))
if '--base' in sys.argv:
 for n in 'EVW':
  q=[i for i in entries if i['g']=='month' and i['n']==n]
  print(n,len(q),sum(i['green'] for i in q),sum(i['hit'] for i in q),[sum(i[k] for i in q) for k in ['net','cut15','cut60']])
else:
 for k,rows in [('候选',sorted(ev.values(),key=lambda x:x['at'])),('开仓复核',att),('逐期余额',ac),('交易账本',tr),('试探逐单',entries),('量价主规则31笔',[i for i in entries if i['g']=='month' and i['n']=='V'])]:export(k,rows)
