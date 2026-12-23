from replay import *
def month(mode='固定',dynamic=True,choice='原中点',cost=1,extra=False,edit=False,hrs=12):
 base=[*A]+([marks[k] for k in adj] if extra else [])+([marks['C37']] if edit else [])
 L=batches(base,mode=mode,choice=choice,cost=cost,hrs=hrs)
 hits=defaultdict(list)
 for z in L:
  if z['u'] is not None:hits[z['u']].append(z)
 pos={};ledger=[];skips=[];balance=100.;low=100.;risk=100.;peak=100.;dd=0;last=0;on=0;end=ix('11-28 00:00')
 fee=cost*.0005;sl=cost*.0006
 def eq(t,i):return balance+sum(z['sign']*z['units']*(mark[s][t][i]-z['openfill']) for s,z in pos.items())
 def observe(t,i):
  nonlocal low,peak,dd,risk
  v=eq(t,i);low=min(low,v);peak=max(peak,v);dd=max(dd,1-v/peak)
  risk=min(risk,v-sum(z['units']*mark[s][t][i]*(mm[s]+fee) for s,z in pos.items()))
 for t in range(ix('10-28 00:00'),end):
  if not pos and not hits.get(t):continue
  for s,z in pos.items():
   amt=-z['sign']*z['units']*R[s].get(t,0)*mark[s][t-1][3]
   balance+=amt;z['funding']+=amt
  observe(t,0)
  if risk<=0:raise ArithmeticError('pressure '+stamp(t))
  equity=eq(t,0)
  for z in sorted(hits.get(t,[]),key=lambda v:v['post']):
   s=z['s'];k=z['k'];P=z['openfill'];d=z['sign']
   if s in pos:skips.append((k,'同币占用'));continue
   u=float(spec[s]['ctVal'])*float(spec[s]['ctMult']);step=u*float(spec[s]['lotSz'])
   target=equity*.05 if dynamic else 5
   Q=math.floor(target*100/P/step+1e-11)*step;N=Q*P
   if Q<u*float(spec[s]['minSz']) or balance+sum(a['sign']*a['units']*(mark[b][t][0]-a['openfill'])-a['N']/100 for b,a in pos.items() if a['u']<t)-sum(a['N']/100 for a in pos.values() if a['u']==t)<N/100+N*(fee+sl):
    skips.append((k,'保证金或张数不足'));continue
   assert N<=target*100+1e-7
   pos[s]={**z,'units':Q,'N':N,'equity':equity,'funding':0.0}
   balance-=N*fee
  if pos:on+=1
  for s,z in list(pos.items()):
   if z['v']!=t:continue
   d=z['sign'];P=z['openfill'];Q=z['units'];V=z['rawexit']*(1-d*sl)
   balance+=d*Q*(V-P)-fee*V*Q
   amount=Q*(d*(V-P)-fee*(P+V))+z['funding']
   assert abs(amount-z['net']*Q/z['qty'])<1e-7
   z.update(realNet=amount,realFees=Q*(P+V)*fee,realSlip=Q*(z['price']+z['rawexit'])*sl,close=V,cash=balance)
   ledger.append(z);del pos[s]
  observe(t,3)
  if risk<=0:raise ArithmeticError('pressure '+stamp(t))
 assert not pos and abs(sum(a['realNet'] for a in ledger)+100-balance)<1e-7
 assert risk>0
 n=len(ledger);wins=sum(z['realNet']>0 for z in ledger)
 return dict(mode=mode,dynamic=dynamic,cost=cost,choice=choice,extra=extra,edit=edit,hrs=hrs,hits=sum(map(len,hits.values())),n=n,wins=wins,cash=balance,low=low,dd=dd,risk=risk,on=on,fees=sum(k['realFees'] for k in ledger),slip=sum(k['realSlip'] for k in ledger),fund=sum(k['funding'] for k in ledger),skips=skips,L=ledger)
if __name__=='__main__':
 outL=[]
 for mode in ['固定','六条合计','扩展十条']:
  for dynamic in (True,False):
   for c in [1,2]:
    try:z=month(mode,dynamic,cost=c)
    except ArithmeticError as e:print(mode,dynamic,c,e);continue
    outL.append(z)
    print(mode,dynamic,c,z['n'],z['wins'],round(z['cash'],4),round(z['low'],2),round(z['dd'],4),z['skips'][:5])
 for mode in ('固定','六条合计'):
  for k in [dict(extra=True),dict(edit=True),dict(hrs=6),dict(hrs=24),dict(choice='近边'),dict(choice='远边')]:
   z=month(mode,**k);outL.append(z);print(mode,k,z['n'],round(z['cash'],2))
 for z in [v for v in outL if v['dynamic'] and v['cost']==1 and v['hrs']==12 and not v['edit'] and not v['extra'] and v['choice']=='原中点']:
  print({k:round(z[k],4) for k in ['cash','fees','slip','fund','low']})
  for s in ['BTC','ETH']:
   l=[k for k in z['L'] if k['s']==s];print(s,len(l),sum(k['realNet']>0 for k in l),round(sum(k['realNet'] for k in l),4))
 with (out/'戊辰_月度资金核对.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow('管理口径 仓位 成本倍数 进场 改价另测 末单另测 小时 触发 成交 净胜 净亏 余额U 净额U 最低权益U 回撤% 手续费U 滑点U 净资金费U 跳过'.split())
  for z in outL:
   w.writerow([z['mode'],'当时权益5%' if z['dynamic'] else '每次5U',z['cost'],z['choice'],z['extra'],z['edit'],z['hrs'],z['hits'],z['n'],z['wins'],z['n']-z['wins'],*[round(u,6) for u in [z['cash'],z['cash']-100,z['low'],z['dd']*100,z['fees'],z['slip'],z['fund']]],' '.join(x[0] for x in z['skips'])])
 with (out/'戊辰_月度逐单流水.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow('管理口径 仓位 编号 币种 方向 发布时间北京时间 开仓时间 平仓时间 开仓时权益U 初始保证金U 合约价值U 含滑点入场价 含滑点退出价 双边手续费U 已含滑点U 净资金费U 净盈亏U 退出类型 平仓后现金U'.split())
  for z in [v for v in outL if v['cost']==1 and v['hrs']==12 and not v['edit'] and not v['extra'] and v['choice']=='原中点']:
   for a in z['L']:
    w.writerow([z['mode'],'当时权益5%' if z['dynamic'] else '每次5U',a['k'],a['s'],'多' if a['sign']==1 else '空',stamp(a['post']),stamp(a['u']),stamp(a['v']),*[round(u,7) for u in [a['equity'],a['N']/100,a['N'],a['openfill'],a['close'],a['realFees'],a['realSlip'],a['funding'],a['realNet']]],a['why'],round(a['cash'],7)])
