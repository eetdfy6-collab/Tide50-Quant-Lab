"""Original archive, offline, no external packages. Uses only ../ref/branch-main.json."""
import csv, io, json, hashlib, math, random
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from statistics import mean, median
from functools import lru_cache

if not __debug__:
    raise ValueError('Assertions are required')
here = Path(__file__).resolve().parent
src = here.parent / 'ref' / 'branch-main.json'
data = src.read_bytes()
digest=hashlib.sha256(data).hexdigest()
assert digest=='832d1b01599bfd9bce818869f5d775403b68602841840772b71617e0ec1734e7'
raw = json.loads(data)
ac = [a for a in raw['accounts'] if a['g'] in ('dev','check') and a['n'] in ('A','F','A2','F2')]
assert len(ac)==46*4
def group(rows,field):
    return [r for r in rows if field=='all' or r['g']==field]
def dt(t):
    return datetime.fromisoformat(t)
def save(name,buf):
    p=here/name
    if not p.exists():
        p.write_bytes(buf)
    assert p.read_bytes()==buf,name
    print('PASS', name,len(buf),hashlib.sha256(buf).hexdigest())
def write(name,rows):
    f=io.StringIO(newline='')
    w=csv.writer(f)
    w.writerow(rows[0].keys())
    for row in rows:
        assert list(row)==list(rows[0])
        w.writerow([round(v,9) if isinstance(v,float) else v for v in row.values()])
    save(name,f.getvalue().encode('utf-8-sig'))
byid=defaultdict(list)
for r in raw['trades']:
    r['risk']=abs(r['stop']/r['entryPrice']-1)
    r['mins']=(dt(r['exit'])-dt(r['entry'])).total_seconds()/60
    r['nominal']=abs(r['q'])*r['entryPrice']
    assert abs(r['fixed']-r['net']*500/r['nominal'])<1e-7
    byid[r['id']].append(r)
for a in ac:
    z=byid[a['id']]
    assert a['count']==len(z) and a['samples']==15*1440
    assert abs(100+sum(r['net'] for r in z)-a['eq'])<1e-7
    assert sum(r['mins'] for r in z)==a['held']+a['dual']
    a['positions']=a['held']+a['dual']
    a['nominalMinutes']=sum(r['mins']*r['nominal'] for r in z)
    a['stopRiskMinutes']=sum(r['mins']*r['nominal']*r['risk'] for r in z)

# One-to-one matching. With log-distance cost, crossing pairs can always be uncrossed
# without increasing distance or breaking the caliper. Use monotone dynamic programming.
def match(group_rows):
    order=lambda r:(r['risk'],r['k'])
    u,v=[sorted([r for r in group_rows if r['origin']==kind],key=order) for kind in ['fast','breakout']]
    @lru_cache(None)
    def dp(i,j):
        if i==len(u) or j==len(v):
            return (0,0,())
        choices=[dp(i+1,j),dp(i,j+1)]
        d=abs(math.log(u[i]['risk']/v[j]['risk']))
        if d<=math.log(1.25):
            count,err,lst=dp(i+1,j+1)
            choices.append((count-1,err+d,((i,j),)+lst))
        return min(choices)
    n,cost,chosen=dp(0,0)
    # Independent check of maximum cardinality by augmenting paths.
    used={}
    def find(i,seen):
        for j in range(len(v)):
            if j in seen or abs(math.log(u[i]['risk']/v[j]['risk']))>math.log(1.25):
                continue
            seen.add(j)
            if j not in used or find(used[j],seen):
                used[j]=i
                return True
        return False
    assert sum(find(i,set()) for i in range(len(u)))==-n
    return [(u[i],v[j]) for i,j in chosen]
def pair(rows,scope):
    buckets=defaultdict(list)
    for r in rows:
        key=(r['g'],r['s'],r['d'],r['entry'][:7] if scope=='month' else '')
        buckets[key].append(r)
    out=[ij for k in sorted(buckets) for ij in match(buckets[k])]
    assert len({r['k'] for ij in out for r in ij})==2*len(out)
    return out

def ci(groups):
    # Fixed matched cohorts. Resample complete account periods together, stratifying by year.
    rng=random.Random(20261227)
    z=[]
    for j in range(5000):
        u=v=0.0; nu=nv=0
        for h in groups:
            for a,b,c,d in rng.choices(h,k=len(h)):
                u+=a;nu+=b;v+=c;nv+=d
        if nu and nv:z.append(u/nu-v/nv)
    z.sort()
    return z[int(.025*len(z))],z[int(.975*len(z))-1],len(z)
groups=['dev','check','all']
pairs=[];summary=[];controls=[]
for suffix in ['','2']:
    aa=[r for r in ac if r['n']=='A'+suffix]
    ff=[r for r in ac if r['n']=='F'+suffix]
    assert [(r['g'],r['start']) for r in aa]==[(r['g'],r['start']) for r in ff]
    ret=[r for a in aa for r in byid[a['id']] if r['type']=='retest']
    if suffix=='':
        assert len(ret)==210 and sum(r['origin']=='fast' for r in ret)==102
    for scope in ['year','month']:
        matched=pair(ret,scope)
        for u,v in matched:
            pairs.append(dict(plan='A'+suffix,scope=scope,g=u['g'],symbol=u['s'],side=u['d'],
              fastEntry=u['entry'],ordinaryEntry=v['entry'],fastStopPct=100*u['risk'],ordinaryStopPct=100*v['risk'],
              riskRatio=max(u['risk'],v['risk'])/min(u['risk'],v['risk']),
              fastNet=u['net'],ordinaryNet=v['net'],fast500=u['fixed'],ordinary500=v['fixed'],diff500=u['fixed']-v['fixed']))
        for g in groups:
            yz=[(u,v) for u,v in matched if g=='all' or u['g']==g];n=len(yz)
            fast,ordinary=map(list,zip(*yz))
            base=group(ret,g)
            def one(a):
                p=[u['fixed'] for u in fast if u['id']==a['id']]
                q=[v['fixed'] for v in ordinary if v['id']==a['id']]
                return (sum(p),len(p),sum(q),len(q))
            lo,hi,count=ci([[one(a) for a in group(aa,yr)] for yr in (['dev','check'] if g=='all' else [g])])
            orig=[sum(i['origin']==k for i in base) for k in ['fast','breakout']]
            summary.append(dict(plan='A'+suffix,scope=scope,g=g,eligibleFast=orig[0],eligibleOrdinary=orig[1],
                pairs=n,fastWins=sum(i['net']>0 for i in fast),ordinaryWins=sum(i['net']>0 for i in ordinary),
                fastAvg=mean(i['net'] for i in fast),ordinaryAvg=mean(i['net'] for i in ordinary),
                diffAvg=mean(u['net']-v['net'] for u,v in yz),fastAvg500=mean(i['fixed'] for i in fast),
                ordinaryAvg500=mean(i['fixed'] for i in ordinary),diffAvg500=mean(u['fixed']-v['fixed'] for u,v in yz),
                lo500=lo,hi500=hi,validBoot=count,medianGapDays=median(abs((dt(u['entry'])-dt(v['entry'])).total_seconds())/86400 for u,v in yz)))
    for g in groups:
        a=group(aa,g);f=group(ff,g)
        avgA=mean(i['eq'] for i in a);avgF=mean(i['eq'] for i in f)
        for field in ['held','positions','nominalMinutes','stopRiskMinutes']:
            x=mean(i[field] for i in a);y=mean(i[field] for i in f)
            q=y/x
            scaled=100+(avgA-100)*q
            controls.append(dict(plan='F'+suffix,g=g,periods=len(a),metric=field,avgA=x,avgF=y,ratio=q,
                eqA=avgA,eqF=avgF,eqScaledA=scaled,diffFvsA=avgF-avgA,diffScaledAvsA=scaled-avgA,
                diffFvsScaledA=avgF-scaled,shareByScalingPct=100*(scaled-avgA)/(avgF-avgA)))
for st in summary:
    print(st['plan'],st['scope'],st['g'],st['pairs'],*(round(st[k],4) for k in ['fastAvg500','ordinaryAvg500','diffAvg500','lo500','hi500','medianGapDays']))
for r in controls:
    if r['g']=='all' or r['metric']=='held':
        print(r['plan'],r['g'],r['metric'],*(round(r[k],5) for k in ['eqA','eqF','ratio','eqScaledA','diffScaledAvsA','diffFvsScaledA','shareByScalingPct']))
write('配对逐笔.csv',pairs)
write('同环境对照.csv',summary)
write('等暴露静态对照.csv',controls)
