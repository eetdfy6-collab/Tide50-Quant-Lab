import csv,sys,json,hashlib,math,statistics as st,io
from datetime import date,timedelta
from pathlib import Path
from collections import defaultdict
import numpy as np
OUT=Path(__file__).resolve().parent
SRC=OUT.parent/'results'
N=40000
SEED=20261224
periods={'06':'6 月留出','train':'7–9 月','review':'10–11 月','12':'12 月部分','all':'7 月起连续'}
models=['C1','C3']
stats={};days={};deals=defaultdict(dict);manifest=[]
def read(fn):
    b=(SRC/fn).read_bytes()
    manifest.append(f'{hashlib.sha256(b).hexdigest()}  {fn}')
    return b.decode('utf-8-sig')
def rows(fn):return csv.DictReader(io.StringIO(read(fn)))
def check(a,b):
    assert math.isclose(a,b,abs_tol=2e-6),(a,b)
def v(r,k='net'):return float(r[k]) if r else 0.0
def lookup(p,c):return p+'_'+c+'_fixed_1_1'
def pack(seq):
    h=io.StringIO();w=csv.writer(h,lineterminator='\n')
    for row in seq:w.writerow([f'{z:.9f}' if isinstance(z,float) else z for z in row])
    return ('\ufeff'+h.getvalue()).encode()
def write(name,b):
    path=OUT/name
    if '--save' in sys.argv and not path.exists():path.write_bytes(b)
    assert b==path.read_bytes(),name
for stem in ['waitjune','waithistory']:
    for r in rows(stem+'-stats.csv'):stats[r['k']]=r
    for r in json.loads(read(stem+'-daily.json')):days[r['k']]=r['dayEq']
    for r in rows(stem+'-trades.csv'):
        key=(r['signal'],r['s'],r['d'])
        assert key not in deals[r['k']],(r['k'],key)
        deals[r['k']][key]=r
for p in periods:
    for c in ['C0',*models]:
        k=lookup(p,c);s=stats[k]
        assert not s['breach']
        check(len(deals[k]),int(s['n']))
        check(sum(v(r) for r in deals[k].values()),v(s))
        check(sum(days[k].values()),v(s))
summary=[['时段','方案','对照笔数','实验笔数','对照净额','实验净额','总增量','共有笔数','共有净增量','共有且等待笔数','等待中价格改善笔数','等待入价优势bp均值','共有入价贡献U','共有出价贡献U','共有数量变化U','共有费用资金差U','避开亏损笔数','避开亏损增量U','错过盈利笔数','错过盈利增量U','独有笔数','独有增量U','共有等待提前平仓笔数','共有等待延后平仓笔数','共有等待净增量U','未等待共有净增量U']]
detail=[['时段','方案','信号北京时间','标的','方向','组别','对照入场','实验入场','对照出场','实验出场','对照净额U','实验净额U','净增量U','入价优势bp','入价贡献U','出价贡献U','数量变化U','费用资金差U']]
def calc(p,c):
    x=deals[lookup(p,'C0')];y=deals[lookup(p,c)]
    common=0;nonwait=0;improve=[];entry=exits=qty=fric=loss=profit=unique=0.;nl=npf=nu=nc=sooner=later=0
    for key in sorted(set(x)|set(y)):
        a,b=x.get(key),y.get(key)
        diff=v(b)-v(a)
        bp=e=f=q=g=''
        if a and b:
            label='共有等待' if b['kind']=='wait' else '共有直接'
            nc+=1;common+=diff
            bp=int(a['d'])*(v(a,'entry')-v(b,'entry'))/v(a,'entry')*10000
            e=v(a,'q')*(v(a,'entry')-v(b,'entry'))
            f=v(a,'q')*(v(b,'exit')-v(a,'exit'))
            q=(v(b,'q')-v(a,'q'))*(v(b,'exit')-v(b,'entry'))
            g=v(a,'fee')-v(b,'fee')+v(b,'funding')-v(a,'funding')
            check(diff,e+f+q+g)
            entry+=e;exits+=f;qty+=q;fric+=g
            if b['kind']=='wait':
                improve.append(bp);sooner+=b['out']<a['out'];later+=b['out']>a['out']
            else:nonwait+=diff
        elif a:
            if v(a)<0:loss+=diff;nl+=1;label='仅对照亏损'
            else:profit+=diff;npf+=1;label='仅对照非负'
        else:nu+=1;unique+=diff;label='仅实验'
        detail.append([periods[p],c,*key,label,*[(r or {}).get(k,'') for k in ('in','out') for r in (a,b)],v(a),v(b),diff,bp,e,f,q,g])
    A=v(stats[lookup(p,'C0')]);B=v(stats[lookup(p,c)])
    check(B-A,common+loss+profit+unique)
    assert nc+nl+npf==len(x) and nc+nu==len(y)
    return [periods[p],c,len(x),len(y),A,B,B-A,nc,common,len(improve),sum(q>0 for q in improve),st.mean(improve) if improve else '',entry,exits,qty,fric,nl,loss,npf,profit,nu,unique,sooner,later,common-nonwait,nonwait]
for c in models:
    for p in periods:
        r=calc(p,c);summary.append(r)
        print(p,c,*[round(q,3) if isinstance(q,float) else q for q in r[2:]])
intervals=[['方案','观察段','天数','合计净增量U','日均净增量U','日均95%下界','日均95%上界','等长合计95%下界','等长合计95%上界','剔除最大增量日后U','最大增量日']]
daily=[['方案','日期','对照当日变动U','实验当日变动U','净差U','累计净差U']]
for c in models:
    a,b=days[lookup('all','C0')],days[lookup('all',c)]
    dates=sorted(a)
    assert dates==sorted(b)==[(date(2026,7,1)+timedelta(days=j)).isoformat() for j in range(176)]
    data=np.array([b[u]-a[u] for u in dates]);tot=np.cumsum(data)
    for u,x,y in zip(dates,data,tot):daily.append([c,u,a[u],b[u],x,y])
    for n,label in [(175,'7/1–12/22'),(153,'7/1–11/30')]:
        y=data[:n];rng=np.random.default_rng(SEED)
        ix=(rng.integers(0,n,(N,(n+6)//7,1))+np.arange(7))%n
        resampled=y[ix.reshape(N,-1)[:,:n]].sum(1)
        lo,hi=np.percentile(resampled,[2.5,97.5])
        row=[c,label,n,y.sum(),y.mean(),lo/n,hi/n,lo,hi,y.sum()-y.max(),dates[int(y.argmax())]]
        intervals.append(row);print('BLOCK',*[round(v,4) if isinstance(v,float) else v for v in row])
write('paired.csv',pack(detail))
write('effects.csv',pack(summary))
write('bootstrap.csv',pack(intervals))
write('daily.csv',pack(daily))
write('source.sha256',('\n'.join(manifest)+'\n').encode())
print('PASS',len(summary)-1,len(detail)-1,len(intervals)-1,len(daily)-1)
