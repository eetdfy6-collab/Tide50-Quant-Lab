from pathlib import Path
from statistics import mean,median
from collections import defaultdict,Counter
from datetime import datetime
import random,json,csv,math,sys
read=lambda f: json.loads(Path(f).read_bytes())
root=Path('results')
root.mkdir(exist_ok=True)
def dump(name,rows):
    p=root/(name+'.csv')
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with p.open('w',encoding='utf-8-sig',newline='') as fp:
        w=csv.writer(fp);w.writerow(keys)
        for r in rows:w.writerow([round(r[k],9) if isinstance(r.get(k),float) else r.get(k) for k in keys])
    with p.open(encoding='utf-8-sig',newline='') as fp:
        assert len(list(csv.DictReader(fp)))==len(rows)
def near(x,y):assert abs(x-y)<1e-6,(x,y)
def win(a):return sum(z['net']>0 for z in a)
def total(a,k='net'):return sum(z[k] for z in a)
def avg(a):return mean(a) if a else None
def pct(n,t):return 100*n/t if t else None
def rate(a):return pct(win(a),len(a))
def interval(a):
    if len(a)<6:return (None,None)
    gen=random.Random(252612)
    v=sorted(sum(gen.choices(a,k=len(a)))/len(a) for _ in range(5000))
    return v[124],v[4874]
rules={'A':'原版','R':'全部跳过','H':'有限刺穿并收强','V':'缩量','D':'15 分钟里守住 10 次','J':'另一币同向','C':'守位且收强','U':'有限刺穿、收强且缩量','M':'收益预测为正','W':'等 15 分钟走强','Y':'再突破回踩线极值'}
sections={'both':['dev','check'],'dev':['dev'],'check':['check'],'sept':['sept'],'outside':['outside'],'hold':['hold'],'recent':['recent'],'all':['dev','check','sept','outside','hold','recent']}
desc={'both':'主要 46 期','dev':'2025 年 24 期','check':'2026 年 1–11 月 22 期','sept':'新增 2024 年 9 月 2 期','outside':'2024 年 10–11 月 4 期','hold':'2024 年 12 月 2 期','recent':'2026 年 12 月前 15 天','all':'所有 55 期'}
F={};L={};gates={};T=[];A=[];K=defaultdict(list)
for part in ('main','hold','outside','sept'):
    get=lambda suf:read('out/'+part+'-'+suf+'.json')
    F.update({z['key']:z for z in get('features')});L.update({z['key']:z for z in get('labels')});gates.update({z['k']:z for z in get('gate')})
    for prefix in ('','later-'):
        A+=get(prefix+'accounts');T+=get(prefix+'orders')
assert F.keys()==L.keys()
for z in T:
    K[z['id']].append(z)
    near(z['gross']-z['slip']-z['fee']+z['fund'],z['net'])
    near(z['margin']*100,abs(z['q'])*z['entryPrice']);near(z['goal'],max(4,z['margin']*.8))
    if z['why']=='主动止盈':assert z['net']>=z['goal']-1e-6
    if z['type']=='retest':
        f=F[z['k']];assert z['setup']==f['origin']
        if z['n'][0] in 'WY':
            g=gates[z['k']];assert g['arrival']==z['signal'] and g['accept']=='ok' and (z['n'][0]=='W' or g['high'])
        else:assert f['accept'][z['n'][0]]
for r in A:
    b=K[r['id']];assert r['count']==len(b) and r['win']==win(b)
    near(total(b),r['net']);near(r['eq'],100+r['net']);near(r['reb'],r['eq']+.65*r['fee'])
    assert len(set(z['k'] for z in b))==len(b)
    stack={}
    for z in sorted(b,key=lambda z:z['entry']):
        stack={s:t for s,t in stack.items() if t>z['entry']}
        assert z['s'] not in stack and len(stack)<2 and z['signal']<z['entry']<z['exit']
        stack[z['s']]=z['exit']
assert len(A)==1210
dump('逐期账户',A);dump('全部成交',T)
original=[z for z in T if z['n']=='A' and z['type']=='retest']
def gather(z):
 f=F[z['k']];q=gates.get(z['k'],{});row={**z,**{k:v for k,v in f.items() if k not in ['minuteClose','vec','accept']},**L[z['k']],**f['accept']}
 # A is used for ATR in feature data. Rename the acceptance flag, preserving the actual frozen ATR.
 row['ATR']=f['A'];row['confirmPrice']=f['C'];row.pop('A');row.pop('R')
 row.update(W=q.get('accept')=='ok',Y=q.get('accept')=='ok' and bool(q.get('high')),later=q.get('accept','boundary'),moveBP=q.get('moveBP'))
 return row
ledger=[gather(z) for z in original]
main=[z for z in ledger if z['g'] in sections['both']]
assert len(main)==210 and win(main)==77
dump('原版210笔回踩',main);dump('各期原版回踩',ledger)
variants=[];pools=[];buckets=[];controls=[];paired=[];shifted=[]
def randtest(pool,rule):
    sets=defaultdict(list);amt=Counter()
    for z in pool:
        k=(z['signal'][:7],z['s'],z['d']);sets[k].append(z['fixed'])
        if z[rule]:amt[k]+=1
    seen=[z['fixed'] for z in pool if z[rule]]
    if not seen:return (None,None,None)
    rng=random.Random(633259)
    sim=[sum(sum(rng.sample(sets[k],j)) for k,j in sorted(amt.items()))/len(seen) for _ in range(5000)]
    return mean(seen),mean(sim),sum(s>=mean(seen)-1e-10 for s in sim)/50
for group,parts in sections.items():
    pool=[z for z in ledger if z['g'] in parts]
    if pool:
      for field in ['tag30','tag60','tag120','source','age','s','d','liveVolume','why']:
        for val in sorted(set(z[field] for z in pool)):
            a=[z for z in pool if z[field]==val]
            buckets.append(dict(group=group,field=field,value=val,count=len(a),wins=win(a),wr=rate(a),net=total(a),mean=avg([z['net'] for z in a]),fixed=total(a,'fixed')/len(a),tp=sum(z['why']=='主动止盈' for z in a),sl=sum(z['why']=='止损' for z in a)))
    for n in rules:
        good=pool if n=='A' else [] if n=='R' else [z for z in pool if z[n]]
        bad=[z for z in pool if z not in good]
        c=Counter(z['tag60'] for z in good)
        pools.append(dict(group=group,n=n,total=len(pool),kept=len(good),keptWins=win(good),blockedWins=win(bad),blockedLoss=sum(z['net']<0 for z in bad),saved=-sum(min(0,z['net']) for z in bad),missed=sum(max(0,z['net']) for z in bad),originalNet=total(good),follow=c['follow'],lost=c['lost'],undecided=c['open'],missing=c['missing'],totalFollow=sum(z['tag60']=='follow' for z in pool),totalLost=sum(z['tag60']=='lost' for z in pool)))
        if n not in 'ARWY' and group in ['check','dev']:
            val,m,p=randtest(pool,n);controls.append(dict(group=group,n=n,k=len(good),meanFixed=val,randomMean=m,randomAbovePercent=p))
        for s in ['', '2']:
            name=n+s
            arr=[z for z in A if z['n']==name and z['g'] in parts]
            tr=[v for z in arr for v in K[z['id']] if v['type']=='retest']
            profits=sorted([v['net'] for v in tr],reverse=True)
            base=[z for z in A if z['n']=='A'+s and z['g'] in parts]
            basekeys={v['k'] for z in base for v in K[z['id']] if v['type']=='retest'}
            newkeys={z['k'] for z in tr};same=[v for v in tr if v['k'] in basekeys]
            common=[v for z in base for v in K[z['id']] if v['k'] in newkeys and v['type']=='retest']
            assert len(common)==len(same)
            if n in 'WY':
                shifted.append(dict(group=group,n=name,common=len(same),oldWins=win(common),newWins=win(same),oldNet=total(common),newNet=total(same),oldFixed=total(common,'fixed'),newFixed=total(same,'fixed'),meanWaitMoveBp=avg([gates[z['k']]['moveBP'] for z in same]),extra=len(newkeys-basekeys)))
            variants.append(dict(group=group,n=name,r=len(tr),rw=win(tr),rwr=rate(tr),rnet=total(tr),avg=avg(profits),fixed=avg([v['fixed'] for v in tr]),removeBest=sum(profits[1:]) if len(profits)>1 else None,remove3=sum(profits[3:]) if len(profits)>3 else None,matched=len(same),extra=len(newkeys-basekeys),runs=len(arr),pos=win(arr),count=total(arr,'count'),w=total(arr,'win'),wr=pct(total(arr,'win'),total(arr,'count')),tp=total(arr,'tp'),mean=mean(z['eq'] for z in arr),median=median(z['eq'] for z in arr),worst=min(z['eq'] for z in arr),maxDD=max(z['dd'] for z in arr),reb=median(z['reb'] for z in arr),avgFee=mean(z['fee'] for z in arr)))
            for comp in ('A','R'):
                ref={z['start']:z for z in A if z['n']==comp+s and z['g'] in parts}
                diff=[z['eq']-ref[z['start']]['eq'] for z in arr]
                lo,hi=interval(diff)
                paired.append(dict(group=group,n=name,ref=comp+s,runs=len(arr),higher=sum(d>1e-6 for d in diff),lower=sum(d< -1e-6 for d in diff),mean=mean(diff),floor=lo,ceil=hi))
for file,content in [('账户汇总',variants),('原单筛选',pools),('结构与收益',buckets),('等量随机对照',controls),('配对差额',paired),('延迟成交差异',shifted)]:dump(file,content)
print('PASS',len(F),'signals',len(A),'runs',len(T),'orders',len(main),'main retests',win(main),'wins',len(controls)*5000,'draws')
print('MAIN',Counter(z['tag60'] for z in main),sum(not z['liveVolume'] for z in main))
for r in variants:
    if r['group'] in ('sept','check','both') and r['n'] in ('H','Y','Y2','R','A'):
        print(r['group'],r['n'],*(round(r[k],3) if r[k]!=None else '-' for k in ('r','rw','rnet','removeBest','remove3','mean','median','worst','maxDD')))
print('comparison',[z for z in paired if z['group']=='check' and z['n'] in ['H','Y'] and z['ref']=='R'])
data=dict(rules=rules,sections=desc,variants=variants,pools=pools,buckets=buckets,paired=paired,shifted=shifted,controls=controls,ledger=ledger,accounts=A,trades=[z for z in T if z['type']=='retest'])
Path('out/view.json').write_bytes(json.dumps(data,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode())
