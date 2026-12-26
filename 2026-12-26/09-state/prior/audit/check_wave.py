"""Independent W and P audit. Only stdlib. Run from any working directory."""
from pathlib import Path
from array import array
import csv, json, math, datetime as dt
from collections import Counter

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT/'archive'
W=OLD/'prior/base/prior/frozen/base/archive/frozen/core/inputs/wave100'
M=60000
def date(v): return int(dt.datetime.fromisoformat(v+'+08:00').timestamp()*1000)
BEGIN=date('2025-01-01T00:00')
END=date('2026-12-23T10:00')
def read(p): return json.loads(p.read_bytes())
def check(ok, msg):
    if not ok: raise ValueError(msg)
def market(sym):
    # One continuous minute clock. Closes for the 24h prehistory come from warmup bars.
    p=sym+'.json'
    data=[array('d') for _ in range(9)]
    rates={}
    def add(z, start, skip, ts=False):
        check(start+skip*M==BEGIN+len(data[0])*M,('gap',sym,start))
        for t,r in z['f']:
            if t in rates: check(abs(rates[t]-r)<1e-12,('funding',sym,t))
            rates[t]=r
        check(len(z['m'])==len(z['deals']),('length',sym))
        for j in range(skip,len(z['m'])):
            deal=z['deals'][j]
            if ts: check(deal[0]==start+j*M,('clock',sym,j))
            for col,price in zip(data,z['m'][j]+deal[int(ts):]):
                col.append(price)
    chunks=[]
    for f in (ROOT/'jan'/p,*OLD.rglob(p)):
        if W in f.parents or f.parent.name=='forward': continue
        z=read(f)
        chunks.append((z['start'],f))
    for start,f in sorted(chunks):
        z=read(f)
        if f.parent.name=='jan':
            warm=[bar[3] for bar in z['warm']]
            first=z['m'][:480]
        add(z,start,480)
    for mo,marks,tape in [('07','marks/'+p,'tape/'+p),('08','aug/'+sym+'-marks.json','aug/'+sym+'-tape.json')]:
        add(dict(**read(W/marks),**read(W/tape)),date('2026-'+mo+'-01T00:00')-480*M,480)
    add(read(W/'inputs'/('sep-'+p)),date('2026-09-01T00:00')-480*M,480)
    add(dict(**read(W/'inputs'/('main-'+p)),deals=read(W/'prior'/p)),date('2026-10-01T00:00'),0,True)
    check(all(len(x)==(END-BEGIN)//M for x in data),'incomplete tape')
    return data, rates, warm, first

def audit(sym,rows):
    data,rates,warm,first=market(sym)
    o,h,l,c,deal,dh,dl,dc,vol=data
    spec=next(z for z in read(W/'spec/okx_public.json')['instruments']['data'] if z['instId']==sym+'-USDT-SWAP')
    tick=float(spec['tickSz'])
    counts=Counter()
    def prev(col,left,right):
        return [first[j][col] if j<0 else data[col][j] for j in range(left,right)]
    for z in rows:
        def req(ok,msg): check(ok,(z['key'],sym,z['opened'],msg))
        def eq(col,calc): req(abs(float(z[col])-calc)<2e-6,(col,z[col],calc))
        s,i,e=[(int(z[k])-BEGIN)//M for k in ['signal','in','out']]
        d=int(z['d']); maker=int(z['maker']); q=float(z['q'])
        req(z['type']=='range' and maker==int(z['key']=='full_P_base'),'mode')
        req(s%5==0 and 0<i-s<5 and i<=e,'chronology')
        # All levels and direction are frozen strictly before the fill minute.
        a=s//60*60
        hours=[c[j-1] if j>0 else warm[j//60-1] for j in range(a-24*60,a+1,60)]
        den=sum(abs(x-y) for x,y in zip(hours,hours[1:]))
        er=abs(hours[-1]-hours[0])/den if den else 0.
        eq('er',er);req(er<.30,'trend')
        top=max(prev(1,s-365,s-5));bottom=min(prev(2,s-365,s-5))
        mid=(top+bottom)*.5
        floor=bottom+.15*(top-bottom);ceil=top-.15*(top-bottom)
        a=min(prev(2,s-5,s));b=max(prev(1,s-5,s))
        req((a<=floor)!=(b>=ceil),'dual edge')
        req(d==(1 if a<=floor else -1) and d*(c[s-1]-o[s-5])>0,'direction')
        inner=floor if d>0 else ceil
        req(d*(c[s-1]-inner)>0 and d*(mid-c[s-1])>0,'close')
        req(d*(c[i-1]-o[i-1])>0 and abs(o[i]/c[s-1]-1)<=.005,'confirmation')
        edge=bottom if d>0 else top
        eq('edge',edge)
        qbar=s//15*15
        atr=sum(max(max(prev(1,j,j+15)),prev(3,j-1,j)[0])-min(min(prev(2,j,j+15)),prev(3,j-1,j)[0]) for j in range(qbar-210,qbar,15))/14
        rd=math.floor if d>0 else math.ceil
        stop=rd(((min(bottom,a) if d>0 else max(top,b))-d*.25*atr)/tick)*tick
        take=(math.ceil if d>0 else math.floor)((ceil if d>0 else floor)/tick)*tick
        eq('stop',stop);eq('take',take)
        if maker:
            entry=rd(inner/tick)*tick
            req(d*(deal[i]-entry)>=tick-1e-7 and abs(entry/c[s-1]-1)<=.005,'resting price')
            # A minute extreme may confirm fill, never set quote or signal.
            req(vol[i]>0 and d*(entry-(dl[i] if d>0 else dh[i]))>=tick-1e-8,'no penetration')
        else: entry=deal[i]*(1+d*.0006)
        eq('entry',entry)
        req(all(d*(u-edge)>0 and d*(mid-u)>0 for u in [o[i],deal[i],entry]),'outside')
        req(0<d*(entry-stop)<=.02*entry+1e-7 and d*(take-entry)>=2*d*(entry-stop)-1e-7,'geometry')
        fee=abs(q)*entry*(.0002 if maker else .0005)
        eq('entryFee',fee)
        goal=max(4,.8*abs(q)*entry/100)
        eq('goal',goal)
        expected=(take*(1-d*.0006)-entry)*q-fee-abs(q)*take*(1-d*.0006)*.0005
        eq('expected',expected);req(expected>=goal-1e-7,'floor')
        reason=z['reason']
        if reason=='END': raw=dc[e-1]
        elif int(z['out'])%M==M-1:
            req(reason=='SL' and d*((l[e] if d>0 else h[e])-stop)<=0,'wick')
            raw=stop*deal[e]/o[e]
        else: raw=deal[e]
        eq('rawOut',raw)
        exit_price=raw*(1-d*.0006)
        eq('exit',exit_price)
        fees=fee+abs(q)*exit_price*.0005;eq('fee',fees)
        funding=-q*sum(rates[BEGIN+j*M]*c[j-1] for j in range((i//480+1)*480,e+1,480))
        eq('fund',funding)
        net=(exit_price-entry)*q-fees+funding
        eq('net',net)
        if reason=='TP': req(net>=goal-1e-6 and d*(o[e]-take)>=0,'TP')
        counts[z['key']]+=1
    return counts

if __name__=='__main__':
    keys=('full_W_base','full_P_base')
    with (ROOT/'out/orders.csv').open(encoding='utf-8-sig',newline='') as f:
        rows=[z for z in csv.DictReader(f) if z['key'] in keys]
    counts=Counter()
    for sym in ['BTC','ETH']:
        counts.update(audit(sym,[r for r in rows if r['s']==sym+'USDT']))
    check(set(counts)==set(keys) and sum(counts.values())==len(rows),'missing trades')
    print('PASS wave audit',dict(counts),'direction, ER, stop, entry, exit, fees, funding, net')
