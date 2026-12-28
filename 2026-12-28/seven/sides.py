from audit7 import *
acc={};ft=0;refs=0
for group in ('dec','y23','y24','month','carry'):
 a=read(root/('split'+group+'.json'));by=co.defaultdict(list)
 for t in a['trades']:by[t['id']].append(t)
 for r in a['accounts']:
  m='连续'if group=='carry'else r['start'][:7]
  tag=r['n'][2:];c=int(tag[-1])if tag[-1]in '23'else 1
  k='triple' if tag.startswith('triple')else 'guard';sgn=1 if 'Long'in tag else -1
  key=(m,k,c,sgn);assert key not in acc;acc[key]=r
  ts=by[r['id']];ft+=len(ts)
  assert all(t['d']==sgn for t in ts)
  assert len(ts)==r['count']and sum(t['net']>0 for t in ts)==r['win']
  near(50+total(ts),r['eq'])
  for item in ['fee','slip','fund']:near(sum(t[item]for t in ts),r[item])
  for t in ts:
   q=t['q'];u=t['entryPrice'];v=t['exitPrice']
   assert r['start']<t['signal']<t['entry']<t['exit']<=r['end'] and 0<t['margin']<=.05*t['eq']+1e-6 and sgn*q>0
   near(abs(q)*u,t['margin']*100);near(t['goal'],max(4,.8*t['margin']))
   near(t['entryRaw']*(1+sgn*.0006*c),u);near(t['exitRaw']*(1-sgn*.0006*c),v)
   near(abs(q)*(u+v)*c*.0005,t['fee']);near(q*(v-u)-t['fee']+t['fund'],t['net'])
   if t['why']=='主动止盈':assert t['net']>=t['goal']-1e-7
   if c>1:assert t['fund']<=0
  if all(t['d']==sgn for t in tt[m,k,c]) and len(ts)==len(tt[m,k,c]):
   near(r['eq'],aa[m,k,c]['eq']);refs+=1
assert len(acc)==564
print('separate',len(acc),ft,refs)
summary=[];ledger=[]
for k in ('guard','triple'):
 for c in (1,2,3):
  for s in [1,-1]:
   title='只多'if s==1 else '只空'
   rr=[acc[m,k,c,s]for m in ms];carry=acc['连续',k,c,s]
   n=sum(r['count']for r in rr);wins=sum(r['win']for r in rr)
   summary.append(dict(方案=modes[k],成本档=c,方向=title,月数=45,开仓笔数=n,净胜率=100*wins/n if n else None,月均净额=st.mean(r['net']for r in rr),月中位=st.median(r['net']for r in rr),最大月内回撤=max(r['dd']for r in rr),亏损月=sum(r['net']<0 for r in rr),无交易月=sum(r['count']==0 for r in rr),翻倍月=sum(r['eq']>=100 for r in rr),补测月末=acc['2022-12',k,c,s]['eq'],连续期末=carry['eq'],连续回撤=carry['dd'],连续开仓=carry['count']))
  for m in ms+['2022-12','连续']:
   a,b=[acc[m,k,c,s]for s in (1,-1)]
   n=a['count']+b['count'];w=a['win']+b['win']
   ledger.append(dict(方案=modes[k],成本档=c,时间=m,只多期末U=a['eq'],只空期末U=b['eq'],只多笔数=a['count'],只空笔数=b['count'],合计本金U=100,合计期末U=a['eq']+b['eq'],合计笔数=n,净胜笔数=w,合计净胜率=100*w/n if n else None,三项达标=int(a['eq']+b['eq']>=200 and n>=40 and 4*w>=3*n)if m!='连续'else None))
for k in ('guard','triple'):
 for c in [1,2,3]:
  r=[z for z in ledger if z['成本档']==c and z['方案']==modes[k]and z['时间']in ms]
  print('total',k,c,sum(z['合计笔数']for z in r),sum(z['净胜笔数']for z in r),round(st.mean(z['合计期末U']for z in r)-100,4))
write('单向账户',summary);write('多空分户明细',ledger)
