from lib import *
out=Path('room')
names='DEVABCFLMQabcflmq'
def group(r):return '最近25天' if r['g']=='recent' else '新留出' if r['g']=='jan' else '自然月' if r['g']=='month' else r['start'][:4]
def signed(p,k):return 100*(p/k-1)
def net(t,u,r):
 f=.001 if r['n'].endswith('2') else .0005;sl=f*1.2
 tape=V[t+1:u+1,0].copy()
 if u==idx(r['end']):tape[-1]=V[u-1,3]
 flow=np.zeros(u-t)
 for j in range(t-t%480+480,u+1,480):flow[j-t-1]-=r['q']*F[j]*M[j-1,3]
 v=r['q']*((1-sl)*(1-f)*tape-(1+f)*r['entryPrice'])+np.cumsum(flow)
 near(v[-1],r['net'])
 # At t+k detect the net threshold, next quote has to qualify again. Respect original exits at u.
 goal=r['goal']
 first=next((k for k in range(1,len(v)-1) if min(v[k-1],v[k])>=goal),None)
 if first is not None:
  assert t+1+first<u
  new=float(v[first])
  assert new>=goal
  when=on(t+1+first)
 else:new=r['net'];when=None
 return float(v.max()),float(v.min()),new,when
@lru_cache(None)
def ceilings(t):
 z=[hour(h) for h in range((t//60-96)*60,t//60*60,60)]
 assert len(z)==96
 return max(x[1] for x in z[-24:]),st.median(max(y[1] for y in z[k:k+12])/z[k][0]-1 for k in range(0,96,12))
def pre_equity(orders,j):
 # BTC enters before ETH. Include any exits and funding settled at this timestamp.
 bal=100.
 for r in orders:
  t=idx(r['entry']);u=idx(r['exit'])
  if t>=j:continue
  if u<=j:bal+=r['net'];continue
  assert r['s']=='ETHUSDT'
  m,_,f,_=bars[r['s']];q=r['q'];fee=.001 if r['n'].endswith('2') else .0005
  bal+=q*(m[j,0]-r['entryPrice'])-abs(q)*r['entryPrice']*fee
  for k in range(t-t%480+480,j+1,480):bal-=q*f[k]*m[k-1,3]
 return bal
def verify(z,f):
 byid=defaultdict(list)
 for r in z['trades']:
  byid[r['id']].append(r)
  assert idx(r['entry']) not in off[r['s']] and idx(r['exit']) not in off[r['s']]
  if r['g']=='jan':assert all(on(j) not in empty[r['s']] for j in [idx(r['entry']),min(idx(r['exit']),idx(r['end'])-1)])
 for a in z['accounts']:
  orders=byid[a['id']]
  check(a,orders);near(a['eq']+.65*a['fee'],a['reb'])
  assert sum(idx(r['exit'])-idx(r['entry']) for r in orders)==a['held']+a['dual']
  assert a['low']>0 and a['n'][0] in names
 origins=index(z['trials'],lambda r:r['at'])
 logs=index(z['attempts'],lambda r:(r['id'],r['at'],r['t']))
 shots=index([r for r in z['trades'] if r['type']=='tap'],lambda r:(r['id'],r['setup'],r['entry']))
 seen=set();used=set();filled=set()
 for a in z['accounts']:
  if a['n']!='D':continue
  lo=idx(a['start']);limit=idx(a['end'])
  for t,first,e,atr,formed,k,dep,prior,active,_ in sequence(lo,limit):
   if k!=2 or not active:continue
   key=on(t+5);seen.add(key);i=origins[key];c=M[t+4,3]
   assert idx(i['first'])==first+5 and idx(i['formed'])==formed
   vol=volume[t:t+5].sum();med=np.median(volume[t-100:t].reshape(20,5).sum(axis=1))
   eff=(c-M[t-1,3])/atr*med/vol;gate=vol>=med and eff>=.25
   assert ('V' in i['arms'])==gate
   for x,y in [(e,'edge'),(atr,'atr'),(c,'close'),(vol,'vol'),(med,'med'),(eff,'eff')]:near(i[y],x)
   for char in names[1:]:
    if (char=='V' or char.islower()) and not gate:continue
    v=char.upper()
    for suffix in ('','2'):
     who=a['id'][:-1]+char+suffix
     for delay in (1,6):
      j=t+5+delay;lk=(who,key,on(j))
      rec=logs[lk];used.add(lk);m=M[j,0];near(m,rec['px'])
      ok=e-atr/4<=m<=e+atr/4
      assert rec['priceOK']==ok
      status=rec['outcome'];opening=status=='管理持仓'
      assert opening==(lk in shots)
      if rec['busy'] or not ok or abs(m/c-1)>.005 or m-c>atr/2:
       assert status in ('busy','price','价格偏离') and 'q' not in rec;break
      eq=pre_equity(byid[who],j)
      fee=.001 if suffix else .0005;sl=fee*1.2
      quote=V[j,0]*(1+sl)
      q=math.floor(eq*5/quote*1e4+1e-10)/1e4
      if status=='可用余额或数量受限':assert q<.0001;break
      goal=max(4,.008*q*quote)
      dist=min(.02,max(.008,2*atr/c))
      take=math.floor(quote*(1+2*dist)*10)/10
      target=(goal/q+(1+fee)*quote)/(1-fee)/(1-sl)
      full=max(take,target);h,stretch=ceilings(t)
      known=h>max(e,m);drop=c>e>=m
      upper=m*(1+stretch)
      for x,y in [(eq,'eq'),(q,'q'),(goal,'goal'),(fee,'F'),(sl,'SL'),(quote,'entry'),(h,'h24'),(upper,'budget'),(take,'take'),(target,'minExit'),(full,'full')]:near(x,rec[y])
      assert bool(known)==rec['known'] and bool(drop)==rec['drop']
      assert (not known or h>=target)==rec['passNet'] and (not known or h>=full)==rec['passFull'] and (upper>=full)==rec['passRange']
      expected='管理持仓'
      if delay==1:
       if drop and v in 'AQ':expected='cancel'
       elif drop and v in 'BC':expected='wait' if j+5<limit else 'expired'
       elif v=='F' and known and h<target:expected='net'
       elif v in 'LQ' and known and h<full:expected='full'
       elif v=='M' and upper<full:expected='range'
      assert status==expected,(who,key,status,expected)
      if opening:
       filled.add(lk);r=shots[lk]
       assert idx(r['signal'])==j-1 and r['d']==1 and r['s']=='BTCUSDT'
       for x,y in [(q,'q'),(goal,'goal'),(take,'take'),(quote,'entryPrice')]:near(x,r[y])
       peak,trough,early,when=net(j,idx(r['exit']),r)
       p={**r,'group':group(i),'close':c,'price':m,'K':e,'atr':atr,'V':bool(gate),'delay':delay,'dropped':bool(c>e>=M[t+6,0]),'h24':h,'known':bool(known),'minExit':target,'need':full,'budget':upper,'netOK':rec['passNet'],'fullOK':rec['passFull'],'rangeOK':rec['passRange'],'advancePct':signed(target,V[j,0]),'fullPct':signed(full,V[j,0]),'roomPct':signed(h,V[j,0]) if known else None,'peakNet':peak,'worstNet':trough,'everNet':peak>=goal,'earlyNet':early,'earlyTime':when,'change':early-r['net']}
       detail.append(p)
      if status!='wait':break
      cl=M[t+9,3];late=M[t+11,0];up=trend((t+10)//60*60)[0]
      recovery=e<cl<=e+atr/4 and late>e and up
      intervening=any(r['s']=='BTCUSDT' and j<=idx(r['entry'])<j+5 for r in byid[who])
      near(cl,rec['cl']);near(late,rec['lateMark'])
      assert rec['trend']==up and rec['recover']==recovery and rec['intervening']==intervening
      if intervening or (v=='C' and not recovery):break
 assert seen==set(origins) and used==set(logs) and filled==set(shots),(len(seen),len(used),len(logs),len(shots))
 if f.stem not in ('jan','recent'):
  base=read(Path('flow/out')/f.name)
  for k in ['accounts','trades']:
   match=lambda z:[i for i in z[k] if i['n'][0] in 'DEV']
   assert match(z)==match(base)
   count[k]+=len(match(z))
  assert base['trials']==z['trials']
 print('PASS',f.stem,len(z['accounts']),len(z['trades']),len(seen),len(used),flush=True)
ac=[];tr=[];ev=[];att=[];detail=[];count=Counter();empty={}
if present:
 for s in bars:
  z=read(out/'jan'/(s[:3]+'.json'));empty[s]={on(z['start']//60000-start+j) for j,v in enumerate(z['deals']) if v[4]==0}
 print('PASS check zero-volume minutes', {s:len(v) for s,v in empty.items()})
for f in sorted((out/'out').glob('*.json')):
 if not present and f.stem=='jan':continue
 if '--month' in sys.argv and f.stem!='month':continue
 z=read(f);verify(z,f)
 ac+=z['accounts'];tr+=z['trades'];ev+=z['trials'];att+=z['attempts']
assert len(set(a['id'] for a in ac))==len(ac)
assert len(detail)==sum(i['type']=='tap' for i in tr)
print('PASS independently verified',len(ac),len(tr),len(ev),len(att),len(detail),dict(count))
if '--month' not in sys.argv:
 assert len(ac)==34*(68+4*present) and count['accounts']==402
 for k,rows in [('逐期账户',ac),('完整逐单',tr),('候选',ev),('下单复核',att),('新增多单',detail)]:export(k,rows)
