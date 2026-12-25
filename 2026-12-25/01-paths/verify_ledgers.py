"""Independent offline checks of the Tide50 experiments. Python 3.10+, no third-party imports.
Checks posted trades, not the decision to skip potential trades. Risk-cut paths can include
unreported open exposures, so only complete paths are reconciled at every midnight.
"""
from pathlib import Path
from datetime import datetime, timedelta
from functools import lru_cache
from collections import defaultdict
from math import isclose
import csv, json, os, sys, hashlib, bisect

if not __debug__: raise RuntimeError("Run without optimization so all assertions execute")
HERE = Path(__file__).resolve().parent
BARS = Path(os.environ.get('TIDE_BARS', str(HERE/'inputs/wave100')))
RES = HERE/'results'
EPOCH = datetime(1970,1,1,8)
M = 60_000
DAY = 1440
def read(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def rows(p):
    with p.open(encoding='utf-8-sig',newline='') as f:
        yield from csv.DictReader(f)
@lru_cache(maxsize=None)
def minute(s):return int((datetime.fromisoformat(s)-EPOCH).total_seconds()/60)
def day(t):return (t+480)//DAY
def eq(a,b,err=0.000002):
    assert isclose(float(a),float(b),abs_tol=err,rel_tol=1e-9),(a,b)

def load(asset):
    m=[];q=[];f={}
    def add(bar,tape,offset):
        m.extend(bar['m'][offset:]);q.extend(tape['deals'][offset:])
        for t,rate in tape['f']:
            key=t//M
            if key in f:eq(f[key],rate,1e-12)
            f[key]=rate
    h=read(HERE/'holdout'/f'{asset}.json')
    add(h,h,0)
    add(read(BARS/f'marks/{asset}.json'),read(BARS/f'tape/{asset}.json'),480)
    add(read(BARS/f'aug/{asset}-marks.json'),read(BARS/f'aug/{asset}-tape.json'),480)
    a=read(BARS/f'inputs/sep-{asset}.json');add(a,a,480)
    a=read(BARS/f'inputs/main-{asset}.json')
    prior=read(BARS/f'prior/{asset}.json')
    assert all(v[0]==h['start']+(len(q)+j)*M for j,v in enumerate(prior))
    a['deals']=[v[1:6] for v in prior]
    add(a,a,0)
    b=read(HERE/f'forward/{asset}.json')
    assert b['start']==h['start']+M*len(q)
    add(b,b,0)
    assert len(q)==len(m)==(b['end']-h['start'])//M
    return h['start']//M,m,q,sorted(f),f
sources={s+'USDT':load(s) for s in ['BTC','ETH']}
spec={r['instId'].split('-')[0]+'USDT':r for r in read(BARS/'spec/okx_public.json')['instruments']['data']}
def check(a,trades,daily):
    lo,hi=minute(a['lo']),minute(a['hi']);delay=int(a['delay'])
    cost=int(a['cost']);fr=.0005*cost;sl=.0006*cost
    agg=defaultdict(float);days=defaultdict(float);events=[];grosswins=positive=0
    targets=[];run=streak=0;seen=set()
    for r in trades:
        s=r['s'];offset,m,q,keys,rates=sources[s]
        u,v=minute(r['in']),minute(r['out']);sig,setup=minute(r['signal']),minute(r['setup'])
        assert lo<=setup<=sig<u<=v<=hi and v-u<=720 and sig%15==setup%15==0
        assert (s,sig) not in seen
        seen.add((s,sig))
        assert delay<u-sig<60 if r['kind']=='wait' else delay<=u-sig<5
        assert v<hi or r['why']=='END'
        if r['why']=='TIME':assert v-u==720
        if r['why']=='END':assert v==hi
        d=int(r['d']);size=float(r['q']);assert d in (-1,1) and d*size>0
        fee,slip,fund,gross,net=[float(r[k]) for k in ['fee','slip','funding','gross','net']]
        ii,oo,entry,exit_,nom,stop,take,goal=[float(r[k]) for k in ['rawIn','rawOut','entry','exit','notional','stop','take','goal']]
        rule=spec[s];step=float(rule['lotSz'])*float(rule['ctVal'])*float(rule['ctMult'] or 1)
        eq(size/step,round(size/step));eq(ii,q[u-offset][0]);eq(entry,ii*(1+d*sl));eq(exit_,oo*(1-d*sl))
        assert 0<nom<=500.000001 and (entry-stop)*d>0 and (take-entry)*d>0
        eq(nom,abs(size)*entry);eq(r['margin'],nom/100)
        if a['mode'] in ('one','fixed'):assert nom+entry*step >= 499.99999
        eq(goal,nom*.008 if a['mode']=='relative' else 4)
        if r['why']=='TP':
            assert net+1e-8>=goal and d*(m[v-offset][0]-take)>=-1e-7
            targets.append(net)
        if r['why']=='END':eq(oo,q[v-offset-1][3])
        elif r['why'] in ('SL','MOVE'):
            if r['why']=='MOVE':
                tick=float(rule['tickSz'])
                import math
                stop=(math.ceil if d>0 else math.floor)(entry*(1+d*.0025)/tick)*tick
            mark=m[v-offset]
            assert (mark[2 if d>0 else 1]-stop)*d<=1e-7
            eq(oo,q[v-offset][0]*(1 if d*(mark[0]-stop)<=0 else stop/mark[0]))
        else:eq(oo,q[v-offset][0])
        events.extend([(u,1,s),(v,2 if v==u else 0,s)])
        eq(gross,size*(oo-ii));eq(fee,abs(size)*(entry+exit_)*fr);eq(slip,abs(size)*(ii+oo)*sl)
        eq(net,size*(exit_-entry)-fee+fund)
        fs={t:-size*rates[t]*m[t-1-offset][3] for t in keys[bisect.bisect_right(keys,u):bisect.bisect_right(keys,v)]}
        eq(fund,sum(fs.values()))
        lastday=day(v-1 if v==hi else v)
        if lastday!=day(u):
            assert lastday==day(u)+1
            midnight=lastday*DAY-480
            marked=(m[midnight-offset-1][3]-entry)*size-nom*fr+sum(z for t,z in fs.items() if t<midnight)
            days[day(u)]+=marked;days[lastday]-=marked
        days[lastday]+=net
        for k,z in [('fees',fee),('slip',slip),('raw',gross),('funding',fund),('net',net)]:agg[k]+=z
        positive+=int(net>0);grosswins+=max(0,net)
        run=(run+1) if net<0 else 0;streak=max(run,streak)
    live=set()
    for t,action,s in sorted(events):
        if action==1:
            assert s not in live
            live.add(s);assert len(live)<=(2 if a['mode']=='fixed' else 1)
        else:live.remove(s)
    assert not live
    n=len(trades)
    assert n==int(a['n']) and positive==int(a['w']) and streak==int(a['streak'])
    if n:eq(a['wr'],positive*100/n)
    assert len(targets)==int(a['tps'])
    if targets:eq(a['minTake'],min(targets))
    for k in ['raw','fees','slip','funding']:eq(a[k],agg[k])
    if a['breach']:
        assert not a['net'] and not a['reb65']
        return
    net=agg['net'];eq(net,a['net']);eq(a['reb65'],net+.65*agg['fees'])
    if n:eq(a['avg'],net/n)
    assert sorted(day(minute(k)) for k in daily)==list(range(day(lo),day(hi-1)+1))
    for date,gain in daily.items():eq(gain,days[day(minute(date))])
    eq(net,sum(daily.values()));eq(a['bestDayRemoved'],net-max(0,max(daily.values())))

def verify():
    controls={};total=N=fail=paired=days=0
    labels=['history','june','waithistory','waitjune']
    for extra in ['fixhistory','fixjune']:
        if (RES/(extra+'-stats.csv')).exists() or '--fixed' in sys.argv:labels.append(extra)
    for label in labels:
        stats=list(rows(RES/(label+'-stats.csv')))
        paths=read(RES/(label+'-daily.json'));daily={z['k']:z['dayEq'] for z in paths}
        assert len(daily)==len(paths)==len(stats)==len({a['k'] for a in stats})
        trades=defaultdict(list)
        for row in rows(RES/(label+'-trades.csv')):trades[row['k']].append(row)
        assert set(trades).issubset(daily)
        for a in stats:
            k=a['k'];tr=trades[k];d=daily[k]
            try:check(a,tr,d)
            except Exception:
                print('FAILED',label,k);raise
            total+=1;N+=len(tr);fail+=bool(a['breach']);days+=len(d) if not a['breach'] else 0
            if a['id'] in ('A0','C0'):
                canonical=k.replace('_C0_','_A0_')
                group=[{j:v for j,v in a.items() if j not in ('id','k')},[{j:v for j,v in r.items() if j!='k'} for r in tr],d]
                if canonical in controls:
                    paired+=1
                    assert controls[canonical]==group
                else:controls[canonical]=group
        print('PASS',label,len(stats),sum(map(len,trades.values())))
    print('PASS ledgers',total,'rows',N,'cut',fail,'daily',days,'control pairs',paired)
if __name__=='__main__':verify()
