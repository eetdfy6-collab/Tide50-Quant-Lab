"""Read-only independent check of the seven V fills. Stdout is UTF-8 JSON.
python -B -X utf8 audit/seven.py [path/to/prior]
Set --brief to omit trade-level details.
"""
from pathlib import Path
from datetime import datetime, timezone, timedelta
from statistics import median
from math import fsum, isclose
import argparse, csv, json

M=60000
H=60*M
TZ=timezone(timedelta(hours=8))
def time(t):
    return datetime.fromtimestamp(t/1000,TZ).isoformat(timespec='minutes')
def check(ok,label):
    if not ok: raise ValueError(label)
def eq(x,y,label):
    check(isclose(float(x),float(y),abs_tol=2e-7,rel_tol=1e-10),(label,x,y))
def market(z,t,kind='m'):
    check(z['start']<=t<z['end'] and t%M==0,t)
    return z[kind][(t-z['start'])//M]
def er(z,t):
    end=t//H*H
    seq=[market(z,end-i*H-M)[3] for i in range(24,-1,-1)]
    delta=seq[-1]-seq[0]
    span=fsum(abs(a-b) for a,b in zip(seq,seq[1:]))
    return abs(delta)/span if span else 0,100*(seq[-1]/seq[0]-1)
def pre(tape,r):
    """All price/volume features use bars ending no later than the signal or entry boundary."""
    t,u=int(r['signal']),int(r['in']); d=int(r['d'])
    z=tape[r['s']]
    check(t%(5*M)==0 and M<=u-t<=4*M and u%M==0,'chronology')
    prev=[market(z,v) for v in range(t-365*M,t-5*M,M)]
    lo=min(v[2] for v in prev);hi=max(v[1] for v in prev);width=hi-lo
    mid=(hi+lo)/2;left=lo+.15*width;right=hi-.15*width
    sig=[market(z,v) for v in range(t-5*M,t,M)]
    close=sig[-1][3]
    low=min(p[2] for p in sig);high=max(p[1] for p in sig)
    if d==1:
        check(low<=left and high<right and left<close<mid,'long range')
    else:
        check(high>=right and low>left and mid<close<right,'short range')
    eq(r['edge'],lo if d==1 else hi,'reference edge')
    check(d*(close-sig[0][0])>0,'reversal')
    last=market(z,u-M)
    check(d*(last[3]-last[0])>0,'minute confirm')
    vol=lambda a,b:fsum(market(z,j,'deals')[4] for j in range(a,b,M))
    rv=20*vol(t-5*M,t)/vol(t-105*M,t-5*M)
    h,change=er(z,t);peer=next(k for k in tape if k!=r['s'])
    ph,pc=er(tape[peer],t)
    eq(r['rv'],rv,'volume');eq(r['er'],h,'efficiency')
    check(rv>=1 and h<.3,'eligibility')
    return {'signal':time(t),'entry':time(u),'symbol':r['s'],'direction':d,
            'wait_minutes':(u-t)//M,'volume_ratio':rv,'ER24':h,'peer_ER24':ph,
            'move24_pct':change,'peer_move24_pct':pc,'box_width_pct_mid':100*width/mid,
            'signal_close_fraction':(close-lo)/width,'beyond_outer_edge':low<lo or high>hi,
            'minute_before_entry_pct':100*(last[3]/last[0]-1)}
def settle(tape,r):
    u,v=int(r['in']),int(r['out']);d=int(r['d']);q=float(r['q'])
    z=tape[r['s']]
    check(u<v<=z['end'] and d*q>0 and r['maker']=='0','execution')
    entry=market(z,u,'deals')[0]*(1+d*.0006)
    eq(entry,r['entry'],'entry')
    if r['reason']=='END':
        check(v==z['end'],'boundary')
        price=market(z,v-M,'deals')[3]
    elif v%M==M-1:
        j=v//M*M
        candle=market(z,j);stop=float(r['stop'])
        check(r['reason']=='SL' and d*(candle[2 if d>0 else 1]-stop)<=0,'stop')
        price=stop*market(z,j,'deals')[0]/candle[0]
    else:
        price=market(z,v,'deals')[0]
    out=price*(1-d*.0006)
    eq(out,r['exit'],'exit')
    fee=abs(q)*(entry+out)*.0005
    fund=-q*fsum(rate*market(z,j-M)[3] for j,rate in z['f'] if u<j<=v)
    net=q*(out-entry)-fee+fund
    eq(fee,r['fee'],'fee');eq(fund,r['fund'],'funding');eq(net,r['net'],'net')
    eq(float(r['gross'])-float(r['slip'])-fee+fund,net,'reconcile')
    return {'closed':r['closed'],'exit':r['reason'],'net':net,'fees':fee,'fund':fund}
def amount(a):return fsum(float(x['net']) for x in a)
def summary(a):
    return {'n':len(a),'wins':sum(float(x['net'])>0 for x in a),'net':amount(a),
            'median_ER24':median(float(x['er']) for x in a) if a else None,
            'median_volume_ratio':median(float(x['rv']) for x in a) if a else None}
def groups(a):
    result=[]
    for direction in ('1','-1'):
        parts=[]
        for r in [r for r in a if r['d']==direction]:
            if not parts or max(int(z['out']) for z in parts[-1])<=int(r['in']):parts.append([])
            parts[-1].append(r)
        result+=parts
    return sorted(result,key=lambda b:int(b[0]['in']))
def audit(root,brief=False):
    keys=['new_V_base','full_V_base','dev_V_base','check_V_base','new_V_double','new_V_late']
    data={k:[] for k in keys}
    with (root/'out/orders.csv').open(encoding='utf-8-sig',newline='') as f:
        for r in csv.DictReader(f):
            if r['key'] in keys:data[r['key']].append(r)
    a=sorted(data['new_V_base'],key=lambda r:(int(r['in']),int(r['other'])))
    check(len(a)==7 and all(r['type']=='range' for r in a),'V count')
    tape={s+'USDT':json.loads((root/'fresh'/(s+'.json')).read_bytes()) for s in ('BTC','ETH')}
    detail=[{'pre':pre(tape,r),'outcome':settle(tape,r)} for r in a]
    total=amount(a);parts=groups(a)
    eq(fsum(x['outcome']['net'] for x in detail),total,'independent net')
    best=max(a,key=lambda x:float(x['net']));largest=max(parts,key=amount)
    sessions=[dict(summary(p),first=p[0]['opened'],side=p[0]['d'],last=max(v['closed'] for v in p),
                   symbols=[v['s'] for v in p],net_excluding=total-amount(p)) for p in parts]
    result={'method':'Fixed original quantities. Removal only subtracts booked P&L. Same-side intervals form connected components; no claim of independent market events.',
            'periods':{k:summary(data[k]) for k in keys},'entry_day_BJT':{k:summary([v for v in a if v['opened'][:10]==k]) for k in sorted(set(v['opened'][:10] for v in a))},
            'direction':{k:summary([v for v in a if v['d']==k]) for k in ('1','-1')},
            'groups':sessions,'groups_positive':sum(amount(z)>0 for z in parts),
            'net_without_best_trade':total-float(best['net']),'net_without_best_group':total-amount(largest),
            'net_excluding_forced_END':amount([r for r in a if r['reason']!='END']),
            'best_group_share_of_net_pct':100*amount(largest)/total if total else None}
    if not brief:result['trades']=detail
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('root',type=Path,nargs='?',default=Path(__file__).resolve().parents[1]/'prior')
    p.add_argument('--brief',action='store_true')
    a=p.parse_args()
    print(json.dumps(audit(a.root,a.brief),ensure_ascii=False,allow_nan=False,indent=2))
