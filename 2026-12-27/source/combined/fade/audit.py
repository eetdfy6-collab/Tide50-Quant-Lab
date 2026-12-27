from pathlib import Path
import sys
# Reuse the independently implemented candle loader and minute-level balance checks.
p=Path('peer/audit.py').read_text('utf8')
p=p[:p.index('def validate(')]
p=p.replace("exec(compile(base,'room/lib.py','exec'))",'''base=base.replace("exec(compile(src,", """src=src.replace("if sym=='BTCUSDT':", "if sym=='ETHUSDT':")
exec(compile(src,""")
exec(compile(base,'room/lib.py','exec'))''')
exec(compile(p,'peer/audit.py','exec'))
out=Path('fade');winter='--winter' in sys.argv
if winter:
 start=tick('2022-06-09')-480;end=tick('2022-08-08')
 for s in bars:
  z=read(out/(s[:3]+'.json'));assert z['start']//60000==start and z['end']//60000==end
  bars[s]=(np.array(z['m']),np.array(z['deals'])[:,:4],{t//60000-start:v for t,v in z['f']},{480-6000+60*j:r for j,r in enumerate(z['warm'])})
  if s=='ETHUSDT':volume=np.array(z['deals'])[:,4]
a=Path('regime/audit.py').read_text('utf8')
exec(compile(a[a.index('@lru_cache(None)'):a.index('def audit(i)')],'regime/audit.py','exec'))
em,ev,ef,_=bars['ETHUSDT']
def five(t):
 edge=float(em[t-315:t-15,2].min());c=em[t-1,3];half=(edge+c)/2
 small=em[t:t+5,3];over=small>=half;vol=volume[t:t+5];n=int(over.sum())
 share=float(vol[over].sum()/vol.sum()) if vol.sum()>0 else None
 valid=bool(np.all(vol>0))
 assert edge>c
 px=bool(min(small[-1],em[t+6,0])>=half)
 return dict(edge=edge,c=c,half=half,num=n,share=share,last=small[-1],now=em[t+6,0],valid=valid,price=px,follow=bool(valid and n<3 and share<.5 and max(small[-1],em[t+6,0])<half))
def marktest(f,j):
 return bool(f['valid'] and f['price'] and (j in ('P','V') or f['num']>=3) and (j in ('P','T') or f['share']>=.5))
def calc(r,u):
 j=idx(r['entry']);n=2 if r['n'].endswith('2') else 1
 fee=.0005*n;sl=.0006*n
 q=r['q'];x=r['entryPrice'];y=ev[u,0]*(1+sl)
 return q*(y-x)-abs(q)*(x+y)*fee-sum(q*ef[k]*em[k-1,3] for k in range(j-j%480+480,u+1,480))
def gain(j,k):
 x=ev[j,0]*(1-.0006);y=ev[k,0]*(1+.0006)
 return 500/x*(x-y-.0005*(x+y)+sum(ef[t]*em[t-1,3] for t in range(j-j%480+480,k+1,480)))
records=[];features=[];diag=[];issues=[];match=Counter()
for name in (['winter'] if winter else ['y23','y24','years','carry','recent','month','next']):
 data=read(out/'out'/(name+'.json'))
 if not winter:
  old=read(Path('regime/stress')/(name+'.json'))
  for kind in ['accounts','trades']:
   for n in ('U','U2','L','L2'):
    left=[r for r in data[kind] if r['n']==n]
    assert left==[r for r in old[kind] if r['n']==n]
    match[kind]+=len(left)
 dcs=set();accepted=set()
 for i in data['decisions']:
  t=idx(i['signal']);u=idx(i['when']);assert t<u
  h=t//60*60;assert i['h']==on(h)
  m=measure2(i['s'],h,24)
  for k,x in zip('d24 d72 d96 self eff current median'.split(),m):near(i[k],x)
  ok=i['n'][0]=='U' or m[2]*i['dir']>=0 and m[5]>=m[6]
  assert ok==i['yes']
  if not ok:continue
  if i['n'].rstrip('2').endswith('B') and i['kind']=='fast' and t+6>u:
   dcs.add((i['id'],i['signal']));continue
  accepted.add((i['id'],i['s'],i['when']))
 ob={}
 for i in data['observations']:
  t=idx(i['signal']);assert idx(i['time'])==t+6
  j=i['n'].rstrip('2')[1:]
  f=five(t)
  for k,v in f.items():
   if v is None:assert i[k] is None
   else:near(i[k],v)
  assert i['alert']==marktest(f,j)
  key=(i['id'],i['signal']);assert key not in ob;ob[key]=i
  if j=='B':
   assert key in dcs and i['phase']=='待开' and i['net'] is None
   dcs.remove(key)
   if i['result']=='管理持仓':assert f['follow']
   if not f['follow']:assert i['result']!='管理持仓'
  features.append(i)
 by=defaultdict(list)
 for r in data['trades']:
  j=idx(r['entry']);t=idx(r['signal']);u=idx(r['exit']);stop=idx(r['end'])
  assert (r['id'],r['s'],r['entry']) in accepted;accepted.remove((r['id'],r['s'],r['entry']))
  q=abs(r['q']);step=.001 if r['s']=='ETHUSDT' else .0001
  near(q,step*math.floor(5*r['eq']/(r['entryPrice']*step)+1.e-10))
  near(r['goal'],max(4,.8*r['margin']));near(r['fixed'],5*r['net']/r['margin'])
  if r['type']=='fast':
   assert r['d']==-1 and r['s']=='ETHUSDT'
   key=r['id'],r['signal'];v=r['n'].rstrip('2')[1:];at=t+6
   if v=='B':
    assert j==at and ob[key]['result']=='管理持仓'
   else:
    assert 1<=j-t<=4
    if u>at or r['why'] in ('半程失效','延迟失效'):
     i=ob[key];net=calc(r,at);near(i['net'],net)
     assert i['phase']=='持仓' and min(i['last'],i['now'])<i['edge']
     go=i['alert'] and net<=0
     if v in ('A','P','V','T') and go:assert r['why']=='半程失效'
     if v=='D' and go:assert u==at+1
     if r['why']=='半程失效':assert v in ('A','P','V','T') and u==at and go
     if r['why']=='延迟失效':assert v=='D' and u==at+1 and go
    elif r['why']=='收回前低':
     f=five(t);assert u==at and min(f['last'],f['now'])>=f['edge']
    if not v and r['g'] in ('y23','y24','y25','y26','recent','carry','early22','winter') and r['n'] in ['U','L']:
     b={k:r[k] for k in ['id','g','n','signal','entry','exit','why','net','margin','fixed']}
     b.update(可判=int(u>at))
     if u>at:
      f=five(t);net=calc(r,at)
      b.update(f);b.update(六分净额=net,六分折算=net*5/r['margin'],同仓差=net-r['net'],折算差=(net-r['net'])*5/r['margin'])
      for k in ('P','T','V','A'):b[k]=int(marktest(f,k) and net<=0)
      end3=t+180
      if end3<stop and min(volume[at:end3+1])>0:
       b.update(后续上涨=int(em[end3,0]>em[at,0]),后续跌幅=100*(1-em[end3,0]/em[at,0]),后续空净额=gain(at,end3))
      for k in range(5):
       b['收'+str(k+1)]=em[t+k,3];b['量'+str(k+1)]=volume[t+k]
       if r['n']=='U' and r['g'] in ['y23','y24','y25','y26','recent']:records.append(dict(信号=on(t),分钟=on(t+k),开=ev[t+k,0],高=ev[t+k,1],低=ev[t+k,2],收=ev[t+k,3],量=volume[t+k]))
     diag.append(b)
  by[r['id']].append(r);tr.append(r)
 assert not accepted
 for aid,signal in dcs:assert idx(signal)+6>=idx(next(a for a in data['accounts'] if a['id']==aid)['end'])
 for a in data['accounts']:
  batch=by[a['id']];check(a,batch)
  assert a['held']+a['dual']==sum(idx(i['exit'])-idx(i['entry']) for i in batch)
  a.update(持仓百分比=100*a['held']/a['samples'],双仓百分比=100*a['dual']/a['samples'],胜率=100*a['win']/a['count'] if a['count'] else None,均额=a['net']/a['count'] if a['count'] else None)
  if a['g']=='carry':month_curve(a,batch)
  ac.append(a)
 print('PASS audit',name,len(data['accounts']),len(data['trades']),len(data['observations']),flush=True)
assert len(ac)==len({a['id']for a in ac})
prefix='额外' if winter else ''
for k,ls in [('账户',ac),('交易',tr),('五分钟判定',features),('原单对照',diag),('连续月末',monthly),('分钟对账',records)]:
 if ls:export(prefix+k,ls)
print('PASS balances',len(ac),len(tr),len(diag),dict(match))
