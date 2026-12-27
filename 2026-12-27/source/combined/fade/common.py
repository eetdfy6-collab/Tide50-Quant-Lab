import csv,sys,io,json,statistics as st,hashlib,numpy as np
from pathlib import Path
from collections import defaultdict,Counter
folder=Path('fade')
def load(n):
 with (folder/(n+'.csv')).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(n,b):
 p=folder/n
 if '--check' not in sys.argv:p.write_bytes(b)
 assert p.read_bytes()==b,p
def export(n,rs):
 buf=io.StringIO(newline='');w=csv.DictWriter(buf,list(dict.fromkeys(k for row in rs for k in row)));w.writeheader();w.writerows(rs)
 save(n+'.csv',buf.getvalue().encode('utf-8-sig'))
def tot(a,k='net'):return sum(float(x[k]) for x in a)
def avg(a,k):return tot(a,k)/len(a) if a else None
def wins(a,k='net'):return sum(float(x[k])>0 for x in a)
def group(rs,fn):
 a=defaultdict(list)
 for i in rs:a[fn(i)].append(i)
 return a
def active(a):return [i for i in a if i['可判']=='1']
def near(a,b):assert abs(a-b)<1e-6,(a,b)
def bootstrap(a,key,seed):
 q=group(a,lambda i:i['signal'][:10])
 if not q:return dict(日数=0)
 v=np.array([tot(x,key)for x in q.values()])
 r=dict(日数=len(q),最佳单=max(float(i[key])for i in a),去最佳单=tot(a,key)-max(float(i[key])for i in a),去最佳日=v.sum()-max(v))
 if len(v)>=2:
  samples=np.random.default_rng(seed).choice(v,(10000,len(v)),replace=True).sum(axis=1)
  r['区间低'],r['区间高']=np.quantile(samples,[.025,.975])
 return r
def score(a,flag,kind,g,seed=101):
 left=[i for i in a if i[flag]=='1'];right=[i for i in a if i[flag]=='0']
 assert len(left)+len(right)==len(a)
 y=[i for i in left if i['后续空净额']!=''];z=[i for i in right if i['后续空净额']!='']
 q=dict(段=g,规则=kind,可判=len(a),原亏=len(a)-wins(a),预警=len(left),预警原亏=len(left)-wins(left),误拦盈利=wins(left),未报警=len(right),漏掉亏损=len(right)-wins(right),提前改善=wins(left,'同仓差'),预警前向=len(y),预警后反弹=int(tot(y,'后续上涨')),未警前向=len(z),未警后反弹=int(tot(z,'后续上涨')),预警后空均=avg(y,'后续空净额'),未警后空均=avg(z,'后续空净额'),原净额=tot(left),预警净额=tot(left,'六分净额'),同仓变化=tot(left,'同仓差'),折算变化=tot(left,'折算差'))
 q.update(bootstrap(left,'折算差',seed))
 return q
years=['y23','y24','y25','y26']
def periods(a,g):return [i for i in a if (i['g'] in years if g=='四段' else i['g']==g)]
def summary(data,flag,kind,seed=101):
 return [score(periods(data,g),flag,kind,g,seed+j) for j,g in enumerate(years+['四段','recent'])]
