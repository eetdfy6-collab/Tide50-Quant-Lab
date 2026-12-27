from stats import *
idx={i['at']:i for i in ev}
cases=[];summ=[]
for r in en:
 if r['n'] not in ('E','V','W','O','A','F','B','T','K'):continue
 i=idx[r['signal']]
 s=i['close']>i['edge'];f=i['px']>i['edge'];q=r['entryPrice']>i['edge']
 pos=['均未越过','复核才越过','越过又跌回','两次都在上方'][int(f)+2*int(s)]
 cases.append(dict(n=r['n'],g=group(r),signal=r['signal'],entry=r['entry'],type=pos,close=i['close'],level=i['edge'],mark=i['px'],paid=r['entryPrice'],above=q,peak=r['peak'],ever=r['hit'],goal=r['goal'],gross=r['gross'],fee=r['fee'],slip=r['slip'],fund=r['fund'],net=r['net'],why=r['why']))
for g in ['主区间','2024','2023','新增留出']:
 for n in 'EVWOAFBTK':
  rows=[r for r in cases if r['n']==n and r['g']==g]
  if not rows:continue
  for label in ['均未越过','复核才越过','越过又跌回','两次都在上方','成交不高于前高','成交高于前高','两次及成交均未越过']:
   p=[r for r in rows if r['type']==label or (label=='成交不高于前高' and not r['above']) or (label=='成交高于前高' and r['above']) or (label=='两次及成交均未越过' and r['type']=='均未越过' and not r['above'])]
   summ.append(dict(g=g,n=n,pos=label,count=len(p),wins=wins(p),pct=pct(wins(p),len(p)),stops=sum(i['why']=='止损' for i in p),everGoal=sum(i['ever'] for i in p),mean=avg(p,'net'),**cost(p)))
export('关口位置逐单',cases);export('关口位置对照',summ)
print('PASS positions',len(cases),len(summ))
