from stats import *
rows=[];detail=[]
for g in groups:
 for c in ['','2']:
  y=unique([i for i in sel(tr,g,'Y'+c) if special(i)])
  ya=sel(ac,g,'Y'+c)
  for v in names:
   n=v+c;a=sel(ac,g,n);z=sel(tr,g,n);b=[i for i in z if special(i)];o=sel(orders,g,n)
   assert [r['start'] for r in a]==[r['start'] for r in ya]
   ds=[i['eq']-j['eq'] for i,j in zip(a,ya)]
   lo=hi=None
   if g=='main':
    rng=random.Random(20261227);boot=sorted(sum(rng.choices(ds,k=len(ds)))/len(ds) for _ in range(5000));lo,hi=boot[124],boot[4874]
   row=dict(group=g,n=n,name=names[v],periods=len(a),trades=len(z),winPct=100*win(z)/len(z),avgNet=amt(z)/len(z),netSum=amt(z),eq=st.mean(i['eq'] for i in a),worst=min(i['eq'] for i in a),maxDD=max(i['dd'] for i in a),low=min(i['low'] for i in a),heldPct=100*amt(a,'held')/amt(a,'samples'),fee=amt(a,'fee'),slip=amt(a,'slip'),fund=amt(a,'fund'),rebEq=amt(a,'reb')/len(a),delta=st.mean(ds),ciLow=lo,ciHigh=hi,up=sum(d>1e-7 for d in ds),down=sum(d< -1e-7 for d in ds),branch=len(b),wins=win(b),pnl=amt(b),branchFee=amt(b,'fee'),branchSlip=amt(b,'slip'),branchFund=amt(b,'fund'),withoutBest=amt(b)-max((r['net'] for r in b),default=0),count40=sum(i['count']>=40 for i in a),both=sum(i['count']>=40 and i['win']*4>=i['count']*3 for i in a))
   if v in 'PSBJDTWH':
    x=unique(b);same=[y[k] for k in y if k in x];miss=[y[k] for k in y if k not in x]
    row.update(matchY=amt(same),missGain=amt([i for i in miss if i['net']>0]),missLoss=amt([i for i in miss if i['net']<0]),other=sum(ds)-amt(b)+amt(list(y.values())))
    if g not in ['dev','check']:
     for w in o:
      i=y.get(key(w),{});j=x.get(key(w),{})
      detail.append(dict(group=g,n=n,signal=w['signal'],symbol=w['s'],direction=w['dir'],post=w['post'],market=w['market'],limit=w['limit'],status=w['status'],entry=j.get('entry'),exit=j.get('exit'),why=j.get('why'),net=j.get('net'),marketNet=i.get('net'),difference=j.get('net',0)-i.get('net',0),margin=j.get('margin'),firstMinute=w['post']==j.get('entry')))
   rows.append(row)
   if (g=='main' and (not c or v in 'YPBSJ')) or (g in ['march24','early','month','check','dev'] and v in 'YBPSJ' and not c):
    print(g,n,' '.join(str(round(row[k],3)) for k in ('branch','wins','pnl','eq','delta','worst','maxDD','winPct','trades','count40','both','rebEq')), 'CI',round(lo,3) if lo!=None else '',round(hi,3) if hi!=None else '')
table('summary',rows);table('orders',detail);table('accounts',ac);table('trades',[r for r in tr if special(r)])
for r in detail:
 if r['group']=='main' and r['n']=='B' and r['firstMinute']:print(r['post'],r['symbol'],r['direction'],r['net'])
