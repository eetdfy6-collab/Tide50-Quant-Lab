from extra import *
z=read(out/'carry/month.json')
steps=[idx(f'{2025+j//12}-{1+j%12:02d}-01') for j in range(24)]
assert len(z['accounts'])==8 and steps[-1]-steps[0]==699*1440
rows=[]
for a in z['accounts']:
 n=a['n'];b=[i for i in z['trades'] if i['n']==n]
 check(a,b)
 assert a['samples']==699*1440
 for r in b:
  trace(r)
  if n[0] in 'AT' and r['d']==1 and r['s']=='ETHUSDT':assert r['type'] not in ('fast','breakout')
  if n[0] in 'AD':assert r['type']!='tap'
 prev=100.
 for h,j in zip(steps,steps[1:]):
  held=0;balance=100.;entries=0;wins=0;closed=0
  for r in b:
   t=idx(r['entry']);u=idx(r['exit'])
   if t>=j:continue
   entries+=int(t>=h)
   if u<j or u==j==steps[-1]:
    balance+=r['net'];closed+=int(u>=h);wins+=int(u>=h and r['net']>0);continue
   held+=1
   m,_,rates,_=bars[r['s']];q=r['q'];fee=.001 if n.endswith('2') else .0005
   balance+=q*(m[j-1,3]-r['entryPrice'])-abs(q)*fee*r['entryPrice']
   for k in range(t-t%480+480,j,480):balance-=q*rates[k]*m[k-1,3]
  rows.append(dict(方案=n,月份=on(h)[:7],月初参考=prev,开单=entries,平单=closed,盈利平单=wins,月末权益=balance,变化=balance-prev,留仓=held))
  prev=balance
 near(balance,a['eq'])
 assert sum(i['开单'] for i in rows if i['方案']==n)==a['count']==sum(i['平单'] for i in rows if i['方案']==n)
 print('PASS carry',n,a['count'],a['win'],round(a['eq'],4),round(a['low'],4),round(a['dd'],4),max(i['开单'] for i in rows if i['方案']==n))
assert stat['badFill']==stat['offset']==0
export('连续月末',rows);export('连续交易',z['trades']);export('连续账户',z['accounts'])
print('PASS carry audit',len(rows),len(z['trades']))
