"""Extra diagnostic after the later rules were defined. Start a new observation clock at the decision."""
from independent import read,load,ts,ROOT,M,Q,H
import csv,json,math,statistics as st
from collections import Counter
def score(closes,clock,threshold,d,target,limit,edge=None):
    if clock+H>limit:return 'missing'
    c=closes[clock][3]
    for j in range(1,5):
        mark=closes[clock+j*Q][3]
        if d*(mark-c)>=threshold:return 'follow'
        if edge!=None and d*(mark-edge)<=0 or edge==None and d*(mark-c)<=-threshold:return 'lost'
    return 'open'
def summarize(v,field):
    c=Counter(r[field] for r in v)
    return dict(n=len(v),up=c['follow'],down=c['lost'],flat=c['open'],miss=c['missing'])
bars={name:load(name)[0] for name in ['BTC','ETH']}
for source in ['fresh','outside','reserve']:
 for s in bars:
    data=read(source+'/'+s+'.json')
    for j in range(0,len(data['m']),15):
        p=data['m'][j:j+15];t=data['start']+(j+15)*M
        line=(p[0][0],max(z[1] for z in p),min(z[2] for z in p),p[-1][3])
        if t in bars[s]:assert line==bars[s][t]
        bars[s][t]=line
v=read('out/view.json')
A={z['id']:z for z in v['accounts']}
F={z['key']:z for prefix in ('main','hold','outside','sept') for z in read('out/'+prefix+'-features.json')}
diagnosis=[];traces={}
for r in v['trades']:
    z=F[r['k']];t=ts(r['signal']);end=ts(A[r['id']]['end'])
    lines=bars[r['s'][:3]]
    assert t==z['t']+(Q if r['n'][0] in 'WY' else 0)
    def rate(mode):
        return score(lines,t,z['A'],z['d'],None,end,z['E'] if mode=='edge' else None)
    diagnosis.append(dict(g=r['g'],n=r['n'],k=r['k'],asOf=r['signal'],label=rate('edge'),sym=rate('sym'),net=r['net']))
    if r['k'] in traces:continue
    path=[]
    for j in range(-5,10):
        q=z['t']+j*Q
        if q>end:break
        path.append([j,*lines[q]])
    traces[r['k']]=dict(path=path,edge=z['E'],atr=z['A'],age=z['age'],side=z['d'],close=z['C'])
for r in v['ledger']:
    d=next(z for z in diagnosis if z['n']=='A' and z['k']==r['key'])
    assert r['tag60']==d['label']
def output(f,v):
    with (ROOT/'results'/f).open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.DictWriter(fp,fieldnames=list(v[0]));w.writeheader();w.writerows(v)
output('实际决策后走势.csv',diagnosis)
v['paths']=traces
v['diagnosis']={z['k']+'|'+z['n']:z for z in diagnosis}
assert len(v['diagnosis'])==len(diagnosis)
post=[]
for group in ['both','dev','check','sept','outside','hold','recent','all']:
    for n in v['rules']:
        for suff in ['','2']:
            items=[r for r in diagnosis if r['n']==n+suff and (r['g']==group or group=='all' or group=='both' and r['g'] in ('dev','check'))]
            for k in ['label','sym']:
                post.append(dict(period=group,rule=n+suff,metric=k,**summarize(items,k)))
                if n in ('A','Y','W') and group in ['both','dev','check'] and not suff:print(group,n,k,summarize(items,k))
output('独立观察时钟.csv',post)
v['post']=post
(ROOT/'out'/'graph.json').write_bytes(json.dumps(v,ensure_ascii=False,separators=(',',':')).encode())
print('PASS POST',len(traces),'charts',len(diagnosis),'retest rows')
