"""Offline S review. Only the archived development months are read."""
from pathlib import Path
from datetime import datetime as DT, timezone, timedelta
import csv
import sys
import json

ROOT=Path(__file__).resolve().parent.parent
ARCH=ROOT/'archive'
PR=ARCH/'prior'
BASE=PR/'base/prior/frozen/base'
CORE=BASE/'archive/frozen/core'
WAVE=CORE/'inputs/wave100'
TZ=timezone(timedelta(hours=8))
M=60_000
Q=15*M
def time(s):
    return int(DT.fromisoformat(s).replace(tzinfo=TZ).timestamp()*1000)
def cn(t):
    return DT.fromtimestamp(t/1000,TZ).strftime('%Y-%m-%d %H:%M')
def read(p):
    return json.loads(p.read_bytes())
def check(cond, detail):
    if not cond:
        raise ValueError(detail)
START=time('2025-03-01')
END=time('2026-12-23 10:00')
# Earlier chunks include the preceding eight hours of aligned minute marks.
CHUNKS=[
    ('2025-03-01',ARCH/'march'),('2025-05-01',PR/'hold'),
    ('2025-07-01',PR/'base/fresh'),('2025-09-01',PR/'base/prior/hold'),
    ('2025-11-01',BASE.parent/'nov'),('2025-12-01',BASE.parent/'new'),
    ('2026-01-01',BASE/'hold'),('2026-03-01',BASE/'archive/frozen/march'),
    ('2026-04-01',BASE/'archive/frozen/april'),('2026-05-01',BASE/'may'),
    ('2026-06-01',CORE/'holdout'),('2026-07-01','july'),('2026-08-01','aug'),
    ('2026-09-01','sep'),('2026-10-01','main')]
def load(s,needed):
    bars={}
    sym=s[:3]
    for j,(date,part) in enumerate(CHUNKS):
        begin=time(date)
        end=time(CHUNKS[j+1][0]) if j+1<len(CHUNKS) else END
        start=begin if part=='main' else begin-480*M
        times=[t for t in needed if (begin if j else start)<=t<end]
        if not times:
            continue
        if part=='july':
            m=read(WAVE/'marks'/(sym+'.json'))['m']
            p=read(WAVE/'tape'/(sym+'.json'))['deals']
        elif part=='aug':
            m=read(WAVE/'aug'/(sym+'-marks.json'))['m']
            p=read(WAVE/'aug'/(sym+'-tape.json'))['deals']
        elif part=='main':
            m=read(WAVE/'inputs'/('main-'+sym+'.json'))['m']
            p=read(WAVE/'prior'/(sym+'.json'))
        else:
            data=read(WAVE/'inputs'/('sep-'+sym+'.json') if part=='sep' else part/(sym+'.json'))
            if part!='sep':
                check((data['start'],data['end'])==(start,end),(date,'span'))
            m,p=data['m'],data['deals']
            del data
        check(len(m)==len(p)==(end-start)//M,(date,'length'))
        for t in times:
            i=(t-start)//M
            if part=='main':
                check(p[i][0]==t,(s,t,'tape'))
            bars[t]=(*m[i],p[i][int(part=='main')])
        del m,p
    check(len(bars)==len(needed),(s,'missing bars',len(needed)-len(bars)))
    return bars
def edge_prices(r,bars):
    ref=time(r['setup'])
    d=int(r['d'])
    ks={'breakout':[2],'fast':[1],'retest':[1,2]}[r['type']]
    prices=[]
    for k in ks:
        candidates=[bars[t][1 if d>0 else 2] for t in range(ref-(20+k)*Q,ref-k*Q,M)]
        level=(max if d>0 else min)(candidates)
        prev=bars[ref-Q-M][3]
        end=bars[ref-M][3]
        if d*(end-level)>0 and (k==1 and d*(prev-level)<=0 or k==2 and d*(prev-level)>0 and d*(end-prev)>0):
            prices.append(level)
    return prices
def audit(path,key,history=False):
    with path.open(encoding='utf-8-sig',newline='') as f:
        rows=[r for r in csv.DictReader(f) if r['key']==key]
    check(len(rows)>0,(key,'no matching records'))
    fail=eligible=0
    for r in rows:
        check(r['s'] in ('BTCUSDT','ETHUSDT') and r['d'] in ('-1','1'),r)
        check(START<=time(r['setup'])<=time(r['origin'])<=time(r['signal'])<int(r['in'])<=int(r['out'])<=END,r)
        check(cn(int(r['in']))==r['opened'] and cn(int(r['out']))==r['closed'],r)
        if r['reason']=='FAIL':
            check(r['type'] in ('breakout','fast','retest'),r)
    for s in ['BTCUSDT','ETHUSDT']:
        a=[r for r in rows if r['s']==s and r['type'] in ('breakout','fast','retest')]
        eligible+=len(a)
        needed=set()
        for r in a:
            b=time(r['setup'])
            check(b%Q==0,r)
            needed.update(range(b-22*Q,b,M))
            if r['reason']=='FAIL':
                t=int(r['out'])
                check(t%Q==0 and t<END and int(r['in'])<=t-2*Q,r)
                needed.update(range(t-2*Q,t+M,M))
        bars=load(s,needed)
        for r in a:
            options=edge_prices(r,bars)
            check(options,(r,'signal edge not found'))
            if history:
                continue
            edge=float(r['edge'])
            check(any(abs(edge-v)<1e-7 for v in options),(r,'wrong edge',options))
            if r['reason']!='FAIL':
                continue
            fail+=1
            t=int(r['out'])
            d=int(r['d'])
            close1,close2,mark,price=bars[t-Q-M][3],bars[t-M][3],bars[t][0],bars[t][4]
            check(all(d*(v-edge)<0 for v in (close1,close2,mark)),(r,'not adverse',close1,close2,mark))
            check(float(r['net'])<=1e-8,(r,'positive net'))
            if r.get('exit'):
                check(abs(float(r['exit'])-price*(1-d*0.0006))<1e-6,(r,'execution mismatch',price))
            print('FAIL_CHECK',s,cn(t),d,edge,close1,close2,mark,r['net'])
    check(eligible>0,'no structural events')
    print('PASS',key,'orders',len(rows),'eligible',eligible,'FAIL',fail)
if __name__=='__main__':
    if '--market-check' in sys.argv:
        audit(ARCH/'out/full-orders.csv','full_all_C_base',True)
    else:
        audit(ROOT/'out/dev-orders.csv','dev_all_S_base')
