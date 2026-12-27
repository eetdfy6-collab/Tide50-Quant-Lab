from position import *
comparison=[]
for g in groups:
 for base,n in [('E','V'),('E','W'),('E','J'),('E','G'),('E','C'),('O','A'),('O','F'),('O','B'),('O','T'),('O','K')]:
  for suf in ['','2']:
   a,b=({r['signal']:r for r in sub(en,g) if r['n']==j+suf} for j in (base,n))
   if not a:continue
   # Baseline ledger freezes actual outcomes for shared and skipped entries.
   for label,ids in [('共享信号',a.keys()&b.keys()),('未再开',a.keys()-b.keys()),('另开',b.keys()-a.keys())]:
    src=b if label=='另开' else a
    z=[src[k] for k in sorted(ids)]
    comparison.append(dict(g=g,base=base+suf,n=n+suf,kind=label,count=len(z),win=wins(z),net=tot(z),mean=avg(z,'net'),fixed500=tot(z,'fixed')))
export('共享与跳过',comparison)
print('PASS matched',len(comparison))
