from longrun import *
w=read(out/'missed-month.json')
assert len(w['accounts'])==8
for k in ('accounts','trades'):
 subset=lambda zz:[{k:v for k,v in i.items() if k not in ('peak','ever','minNet','gap','zeroFill','minutes','atPeak')} for i in zz[k] if i['n'][0]=='A']
 assert subset(w)==subset(z)
for a in w['accounts']:
 n=a['n'];b=[r for r in w['trades'] if r['n']==n]
 assert n[0] in 'AXJO' and all(r['type']!='tap' for r in b)
 check(a,b)
 for r in b:
  trace(r)
  if r['s']=='ETHUSDT':
   assert r['d']==-1 or r['type'] not in ('fast','breakout')
   if n[0] in 'XO':assert r['signal']!='2026-03-01 04:45'
   if n[0] in 'JO':assert r['signal']!='2026-01-31 22:45'
 print('PASS omitted',n,a['count'],a['win'],round(a['eq'],4),round(a['dd'],4))
assert stat['offset']==stat['badFill']==0
export('漏单压力',w['accounts']);export('漏单逐单',w['trades'])
print('PASS stress audit',len(w['accounts']),len(w['trades']))
