from tickaudit import *
import statistics as st,math,collections as co,itertools
def close(a,b):
 assert abs(a-b)<1e-6,(a,b)
def validate_raw():
 book=load('backup');events={k:v for f in sorted(p.glob('events_*.json')) for k,v in json.loads(f.read_bytes()).items()}
 assert set(book)==set(events)
 for k,a in book.items():
  v=events[k];r=a['rows'];u=v['t'];assert a['match']and all(u<=x[0]<u+M and x[3]>0 for x in r) and len(set(x[1]for x in r))==len(r)
  assert all(i[0]<=j[0]for i,j in zip(r,r[1:]))
  x=[t[2] for t in r];assert [u,x[0],max(x),min(x),x[-1]]==v['bar'][:5]
  close(math.fsum(t[3] for t in r),v['bar'][5])
 return book
def audit():
 run();raw=validate_raw()
 aa={};tt=co.defaultdict(list);rows=[];months=[];aux=[];duals=[];trades=[];ref=load('ref');old=co.defaultdict(list)
 for f in ['carry','y23','y24','winter','external']:
  z=load(f);b=load('b'+f)
  for label in ['accounts','trades']:
   red=[i for i in b[label]if i['n']in('LGguard','LGguard2')];ori=[i for i in z[label]if i['n']in ('LGguard','LGguard2')]
   assert len(red)==len(ori)
   for x,y in zip(ori,red):
    assert {k:v for k,v in y.items()if k!='unfilled'}==x
   z[label].extend(i for i in b[label]if i['n']not in('LGguard','LGguard2'))
  c0=load('c'+f)
  for label in ['accounts','trades']:
   assert [i for i in c0[label]if i['n']in('LGguard','LGguard2')]==[i for i in z[label]if i['n']in('LGguard','LGguard2')]
   z[label].extend(i for i in c0[label]if i['n']not in('LGguard','LGguard2'))
  for i in z['accounts']:assert i['id']not in aa;aa[i['id']]=i
  for t in z['trades']:tt[t['id']].append(t)
 ctr=0
 for label,k in ref:
  if label=='accounts':
   a=aa[k['id']]
   for h in ['eq','win','count','fee','fund','slip','dd','low','held','dual']:close(k[h],a[h])
  else:old[k['id']].append(k)
 for id,l in old.items():
  assert len(l)==len(tt[id])
  for t,q in zip(l,tt[id]):
   assert all(t[k]==q[k]for k in ['s','k','d','signal','entry','exit','why'])
   for h in ['net','fee','fund','slip','entryPrice','exitPrice','margin']:close(t[h],q[h])
   ctr+=1
 scenarios={'gap':(.005,1000),'fastgap':(.005,100),'slowgap':(.005,5000),'thin':(.0025,1000),'fastthin':(.0025,100),'slowthin':(.0025,5000)}
 for id,a in aa.items():
  tag=a['n'][2:].rstrip('2');cost=2 if a['n'].endswith('2')else 1;g=a['g'];z=tt[id];fees=cost*.0005;sl=cost*.0006
  assert len(z)==a['count'] and sum(t['net']>0 for t in z)==a['win']
  close(a['eq'],100+sum(t['net']for t in z))
  for k in ['fee','fund','slip']:close(a[k],sum(t[k]for t in z))
  c=dict(period=g,version=tag,cost=cost)
  idx={t['seq']:t for t in z};assert len(idx)==len(z)
  for t in z:
   q=t['q'];d=t['d'];x=t['entryPrice'];y=t['exitPrice']
   assert t['signal']<t['entry']<t['exit'] and q*d>0 and t['margin']<=t['eq']*.05+1e-7
   close(abs(q)*x,t['margin']*100);close(x,t['entryRaw']*(1+d*sl));close(y,t['exitRaw']*(1-d*sl))
   close(t['fee'],abs(q)*(x+y)*fees);close(t['net'],q*(y-x)-t['fee']+t['fund'])
   if t['why']=='主动止盈':assert t['net']>=max(4,.8*t['margin'])-1e-7
   if tag in ['capstop','tail','mix']:
    f=t['stop']*(1-d*sl);assert q*(f-x)-abs(q)*fees*(x+f)>=-.075*t['eq']-1e-7
   if 'aux'in t:
    v=t['aux'];u=v['touch']//M*M;a0=raw[t['s']+'_'+str(u)]['rows'];gap,delay=scenarios[tag];lim=t['stop']*(1-gap*d)
    close(v['level'],lim);close(v['needed'],abs(q)/(.01 if t['s']=='BTCUSDT'else .1))
    assert min(j[0]for j in a0 if d*(j[2]-lim)<=0)==v['touch']
    need=v['needed'];paid=0
    for tm,trade,price,vol,side in a0:
     if tm<v['touch']+delay or side!=-d:continue
     used=min(need,vol);paid+=price*used;need-=used
     if need<1e-8:break
    assert need<1e-8 and tm==v['at']and u<=tm<u+M and t['exit']==cn(tm)[:16]
    close(t['exitRaw'],paid/v['needed'])
    aux.append(dict(**c,coin=t['s'],signal=t['signal'],entry=t['entry'],stop=t['stop'],gap=gap,delay=delay,touch=cn(v['touch']),at=cn(tm),raw=t['exitRaw'],net=t['net'],pct=100*t['net']/t['eq']))
   if g=='carry'and cost==1:
    trades.append(dict(**c,**{k:t[k]for k in 'seq s d signal entry exit type why entryPrice exitPrice stop q eq margin fee fund slip net'.split()},pct=t['net']*100/t['eq']))
  for e in a['groups'].values():
   positions=[idx[int(i)]for i in e['key'].split('-')]
   assert positions[0]['d']==positions[1]['d']
   duals.append(dict(**c,first=cn(e['first']),last=cn(e['last']),pair=e['key'],minPct=100*e['min'],trigger=cn(e['trigger'])if e['trigger']else'',combinedPct=100*sum(x['net']for x in positions)/e['ref'],firstExit=positions[0]['why'],secondExit=positions[1]['why']))
  worst=sorted(100*t['net']/t['eq']for t in z);ct=[]
  if g=='carry':
   for j in range(23):
    m=f'{2025+j//12}-{1+j%12:02}';part=[i for i in z if i['entry'][:7]==m];ct.append(len(part))
    months.append(dict(**c,month=m,count=len(part),wins=sum(t['net']>0 for t in part),net_by_entry=sum(t['net']for t in part)))
   assert sum(ct)==len(z)
  rows.append(dict(**c,count=len(z),wins=a['win'],WR=a['win']*100/len(z)if z else '',end=a['eq'],net=a['eq']-100,avg=(a['eq']-100)/len(z)if z else '',dd=a['dd'],minEq=a['low'],firstLow=a['obs']['firstLow'],worst=worst[0]if worst else '',worst5=st.mean(worst[:5])if len(z)>=5 else '',heldMin=a['held'],dualMin=a['dual'],pairs=len(a['groups']),pairExits=sum(t['trigger']is not None for t in a['groups'].values()),auxCount=sum('aux'in t for t in z),fallback=len(a.get('unfilled',[])),fee=a['fee'],slip=a['slip'],fund=a['fund'],longs=sum(t['d']>0 for t in z),avgMonth=st.mean(ct)if ct else'',maxMonth=max(ct)if ct else'',months40=sum(j>=40 for j in ct)if ct else''))
 save('summary',rows);save('monthly',months);save('auxiliary',aux);save('overlap',duals);save('trades',trades)
 out=[]
 for src in ['ablate','underwater']:
  v=load(src)
  for a in v['accounts']:
   id=a['id'];tr=[t for t in v['trades']if t['id']==id]
   close(a['eq'],100+sum(t['net']for t in tr))
   if src=='underwater':
    assert tr==tt[id];close(a['eq'],aa[id]['eq']);close(a['dd'],aa[id]['dd'])
    h=a['obs']['trough'];close(a['dd'],100*(1-h['eq']/h['peak']['eq']))
    out.append(dict(n=a['n'],end=a['eq'],dd=a['dd'],peak=cn(h['peak']['t']),high=h['peak']['eq'],lowTime=cn(h['t']),low=h['eq']))
   else:
    if a['n']in ('LGguard','LGguard2'):close(a['eq'],aa[id]['eq'])
    assert not any(t.get('aux') and t['s']=='ETHUSDT' and t['exit'].startswith('2025-08-29 20:30')for t in tr)
    assert any(t['entry']=='2025-08-29 17:01'for t in tr)
 save('peak',out)
 print('OK',len(aa),sum(a['count']for a in aa.values()),ctr,len(aux),sum(r['fallback']for r in rows))
 return rows
if __name__=='__main__':audit()
