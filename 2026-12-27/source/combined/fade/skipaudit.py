from pathlib import Path
import sys
p=Path('fade/audit.py').read_text('utf8')
exec(compile(p[:p.index('records=[];')],'fade/audit.py','exec'))
from common import export,load,years,group,tot,wins
from bisect import bisect_left
@lru_cache(None)
def samples(lo,hi):
 ends=[];cnt=[0]
 for j in range(lo+315,hi-180,15):
  if ends and j<ends[-1]:continue
  if em[j-1,3]<np.min(em[j-315:j-15,2]):
   ends.append(j+180);cnt.append(cnt[-1]+int(em[j+180,0]<em[j+6,0]))
 return ends,cnt
def key(i):return (i['signal'],i['s'],i['type'],i['d'],i['setup'])
dec=[];impact=[];stats=Counter()
ref={i['信号']:i for i in load('前置判定')}
for nm in (['winter'] if winter else ['carry','years','y23','y24','recent','month','next']):
 z=read(out/'skip'/(nm+'.json'));old=read(out/'out'/(nm+'.json'))
 for kind in ['accounts','trades']:
  base=[r for r in old[kind] if r['n'] in ('U','U2','L','L2')]
  assert base==[r for r in z[kind]if r['n']in ('U','U2','L','L2')]
  stats[kind]+=len(base)
 accepted=set()
 for i in z['decisions']:
  t=idx(i['signal']);assert idx(i['when'])>t
  n=i['n'].rstrip('2')
  allowed=n[0]=='U'or i['d96']*i['dir']>=0 and i['current']>=i['median']
  if i['kind']=='fast':
   assert i['dir']==-1 and i['s']=='ETHUSDT'
   ends,cnt=samples(idx(i['start']),idx(i['end']))
   l=bisect_left(ends,t-30*1440+180);h=bisect_left(ends,t)
   num=h-l;dn=cnt[h]-cnt[l]
   assert i['priorN']==num and i['lower']==dn
   if i['g']in years and i['n']=='U':
    r=ref[i['signal']];assert (num,dn)==(int(r['市场事件']),int(r['曾下跌']))
    stats['before']+=1
   allowed=allowed and n[1:]!='C' and not(n[1:]=='G'and num>=10 and 2*dn<=num)
   dec.append(i)
  assert allowed==i['yes']
  if allowed:accepted.add((i['id'],i['when'],i['s']))
 by=group(z['trades'],lambda i:i['id'])
 for r in z['trades']:
  accepted.remove((r['id'],r['entry'],r['s']))
  assert r['n'][1:2]!='C' or r['type']!='fast'
  near(r['goal'],max(4,r['margin']*.8))
  step=.001 if r['s']=='ETHUSDT' else .0001
  near(abs(r['q']),step*math.floor(5*r['eq']/(r['entryPrice']*step)+1e-10))
  tr.append(r)
 assert not accepted
 for a in z['accounts']:
  b=by[a['id']];check(a,b);ac.append(a)
  assert a['held']+a['dual']==sum(idx(i['exit'])-idx(i['entry'])for i in b)
  if a['g']=='carry':month_curve(a,b)
  n=a['n'];v=n.rstrip('2')[1:]
  if not v or a['g']=='month':continue
  x=by[a['id'].replace('_'+n,'_'+n[0]+n[2:])]
  left={key(i):i for i in x};right={key(i):i for i in b}
  assert len(left)==len(x) and len(right)==len(b)
  total=0
  for k in sorted(set(left)|set(right)):
   r=left.get(k);s=right.get(k)
   c='新增'if not r else '跳过'if not s else '同进同出'if(r['entry'],r['exit'])==(s['entry'],s['exit'])else '变时'
   prev=r['net'] if r else 0;now=s['net'] if s else 0;total+=now-prev
   impact.append(dict(段=a['g'],账户=a['id'],版本=n,信号=k[0],币=k[1],类型=k[2],分类=c,原净额=prev,新净额=now,变化=now-prev))
  near(total,a['net']-tot(x))
 print('PASS skip audit',nm,len(z['accounts']),len(z['trades']),flush=True)
if not winter:assert stats['before']==76
prefix='额外停开' if winter else '停开'
for n,rows in [('交易',tr),('账户',ac),('核验',dec),('换单',impact),('连续月末',monthly)]:
 if rows:export(prefix+n,rows)
print('PASS skip balances',len(ac),len(tr),len(dec),dict(stats))
