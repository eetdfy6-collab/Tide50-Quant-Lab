from independent import read,ROOT,ts,M,Q
from statistics import mean,median
import csv,json
from collections import defaultdict
from analyse_helpers import interval
v=read('out/graph.json');F={r['key']:r for r in v['ledger']}
alltrades=[];runs=[];matched=[];trend=[]
for group in ('main','hold','outside','sept'):
    runs.extend(read('out/'+group+'-early-accounts.json'))
    alltrades.extend(read('out/'+group+'-early-orders.json'))
for z in alltrades:
    if z['why']=='首次失守':
        assert z['type']=='retest' and z['net']<=0 and ts(z['signal'])+Q+M==ts(z['exit'])
        path=v['paths'].get(z['k'])
        if path:
            close=next(a[-1] for a in path['path'] if a[0]==1)
            assert z['d']*(close-path['edge'])<=0
    assert abs(z['gross']-z['net']-z['fee']-z['slip']+z['fund'])<1e-6
for z in runs:
    b=[q for q in alltrades if q['id']==z['id']]
    assert len(b)==z['count'] and abs(sum(a['net'] for a in b)-z['net'])<1e-6
def output(f,data):
    with (ROOT/'results'/f).open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
for s in ['', '2']:
    orig={z['k']:z for z in v['trades'] if z['n']=='A'+s}
    late={z['k']:z for z in alltrades if z['n']=='Z'+s and z['type']=='retest'}
    for k in sorted(orig.keys()|late.keys()):
        a=orig.get(k);b=late.get(k);e=a or b
        matched.append(dict(n='Z'+s,g=e['g'],key=k,oldExit=a and a['why'],oldNet=a and a['net'],oldFixed=a and a['fixed'],newExit=b and b['why'],newNet=b and b['net'],newFixed=b and b['fixed'],fixedDelta=(b['fixed'] if b else 0)-(a['fixed'] if a else 0)))
    for group in v['sections']:
        def ok(z):return group=='all' or z['g']==group or (group=='both' and z['g'] in ['dev','check'])
        a=[z for z in runs if ok(z) and z['n']=='Z'+s]
        b=[z for z in alltrades if ok(z) and z['n']=='Z'+s and z['type']=='retest']
        m=[z for z in matched if ok(z) and z['n']=='Z'+s and z['newExit']=='首次失守' and z['oldExit']]
        stat=dict(group=group,n='Z'+s,periods=len(a),w=sum(z['eq']>100 for z in a),mean=mean(z['eq'] for z in a),median=median(z['eq'] for z in a),worst=min(z['eq'] for z in a),dd=max(z['dd'] for z in a),count=sum(z['count'] for z in a),ret=len(b),wins=sum(z['net']>0 for z in b),net=sum(z['net'] for z in b),exits=sum(z['why']=='首次失守' for z in b),compared=len(m),cutWinners=sum(z['oldNet']>0 for z in m),reduced=sum(z['fixedDelta']>0 for z in m),cutCost=sum(z['fixedDelta'] for z in m if z['oldNet']>0),saving=sum(z['fixedDelta'] for z in m if z['oldNet']<=0))
        for ref in ('A','R'):
            lookup={q['start']:q for q in v['accounts'] if q['n']==ref+s and ok(q)}
            delta=[q['eq']-lookup[q['start']]['eq'] for q in a]
            stat['change'+ref]=mean(delta)
            stat['lo'+ref],stat['hi'+ref]=interval(delta)
        trend.append(stat)
        if group in ('both','check','dev','sept'):print('EXIT',*[round(j,2) if isinstance(j,float) else j for j in stat.values()])
v['early']=trend;v['earlyOrders']=[z for z in alltrades if z['type']=='retest']
output('首次失守配对.csv',matched);output('首次失守汇总.csv',trend);output('首次失守重放.csv',runs);output('首次失守交易.csv',alltrades)
(ROOT/'out'/'combined.json').write_bytes(json.dumps(v,ensure_ascii=False,separators=(',',':')).encode())
print('PASS early',len(runs),'runs',len(alltrades),'orders')
