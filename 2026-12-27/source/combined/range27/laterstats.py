from stats import *
a=load('账户')+[r for r in load('确认账户')if r['n']not in('LG','LG2')]
tr=load('交易')+[r for r in load('确认交易')if r['n']not in('LG','LG2')]
mt=load('连续月末')+[r for r in load('确认连续月末')if r['方案']not in('LG','LG2')]
res=[];reb=[];diag=[]
for n in [i+j for i in names+['LGW','LGF'] for j in ('','2')]:
 def read(g):return one(a,g=g,n=n)
 b=read('carry');v=pick(mt,方案=n)
 assert len(v)==23 and sum(int(i['开单'])for i in v)==int(b['count'])
 u=pick(tr,n=n,g='carry')
 r=pick(u,type='range')
 near(total(u),float(b['eq'])-100)
 res.append(dict(版本=n,**{g:float(read(g)['eq'])for g in years},连续期末=float(b['eq']),最大回撤=float(b['dd']),开单=len(u),胜率=100*win(u)/len(u),净额=total(u),均额=avg(u),持仓占比=float(b['held'])*100/float(b['samples']),双仓占比=float(b['dual'])*100/float(b['samples']),月均=len(u)/23,达40月=sum(int(i['开单'])>=40 for i in v),震荡数=len(r),震荡赢=win(r),震荡净额=total(r),趋势净额=total(u)-total(r)))
 for y in years+['carry']:
  z=pick(tr,n=n,g=y);q=pick(z,type='range')
  credits=.65*total(q,'fee');cash=total(q)+credits
  reb.append(dict(段=y,版本=n,震荡数=len(q),毛额=total(q,'gross'),手续费=total(q,'fee'),滑点=total(q,'slip'),资金费=total(q,'fund'),震荡净额=total(q),假设返还=credits,返还后震荡=cash,全户返还后余额=100+total(z)+.65*total(z,'fee'),即使全返震荡=total(q)+total(q,'fee')))
  for p in q:
   e=float(p['entryPrice']);stop=float(p['stop']);d=int(p['d']);cost=float(p['fee'])+float(p['slip'])-float(p['fund'])
   t=dict(段=y,版本=n,信号=p['signal'],币=p['s'],方向=d,退出=p['why'],保证金=p['margin'],毛额=p['gross'],成本=cost,净额=p['net'],返还后=float(p['net'])+.65*float(p['fee']),距离百分比=d*(e-stop)/e*100)
   diag.append(t)
for k,v in [('最终对照',res),('返还敏感性',reb),('震荡逐单',diag)]:export(k,v)
print('PASS confirmation totals',len(res),len(reb),len(diag))
