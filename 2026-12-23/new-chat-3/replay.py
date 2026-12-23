from analysis import *
import math,statistics,csv
from decimal import Decimal,ROUND_HALF_UP
A=[x for x in rows if x['k']!='C37']
S=[x for x in A if x['symbol']=='BTC' and x['sign']==-1]
assert len(S)==32 and len(A)==84
R={};mark={};mm={}
for s in D:
 z=json.loads(Path('source',f'main-{s}.json').read_text())
 mark[s]=z['m'];assert len(D[s])==len(mark[s])
 R[s]={int((t-D[s][0][0])/60000):v for t,v in z['f']}
 assert all(i in R[s] for i in range(ix('10-28 00:00'),ix('11-29 00:00'),480))
 mm[s]=float(json.loads(Path('source',s+'-tier.json').read_text(encoding='utf-8-sig'))['data'][0]['mmr'])
M1={'B21':('11-13 22:37',68800),'B24':('11-14 12:49',67200)}
M2={**M1,'B26':('11-15 00:29',65200)}
M3={'A12':('11-03 10:58',0),'B12':('11-12 01:15',0),'C10':('11-19 23:14',0)}
E={'B19':('11-13 14:49',0),'B20':('11-13 14:49',0),'C23':('11-23 23:21',0),'C24':('11-23 23:19',0)}
actions={'固定':{},'两次改价':M1,'三次调低目标距离':M2,'三次保本':M3,'六条合计':{**M2,**M3},'扩展十条':{**M2,**M3,**E}}
def sim(x,choice='原中点',hrs=12,cost=1,mode='固定',lag=1,best=False,guard=False):
 s=x['symbol'];d=x['sign'];k=x['k'];minute=x['i'];q=D[s]
 fee=.0005*cost;sl=.0006*cost
 begin=minute+1+int(k=='A03');end=minute+hrs*60
 cancel=min(end+1,ix(x['end']) if x['end'] else end+1)
 message,new=actions[mode].get(k,(None,None));tm=ix(message)+lag if message else end+1
 mid=x['mid'];stop=x['sl'];target=x['near']
 if choice=='原中点':entry=mid
 elif choice=='近边':entry=x['lo'] if d<0 else x['hi']
 elif choice=='远边':entry=x['hi'] if d<0 else x['lo']
 else:
  if choice=='市价':entry=q[begin][1]
  else:
   assert choice=='平移0.8%' and d<0
   tick=Decimal(spec[s]['tickSz']);entry=float((Decimal(str(x['before']))*Decimal('1.008')/tick).to_integral_value(ROUND_HALF_UP)*tick)
  target+=entry-mid;stop+=entry-mid
 rec=dict(k=k,sign=d,s=s,post=minute,price=entry,stop=stop,initial=target,choice=choice,hrs=hrs,cost=cost,mode=mode,guard=guard,lag=lag,action=message,changed=False,best=best,
          target=target,why='未触价',u=None,v=None,net=0.,fees=0.,fund=0.,slip=0.,gross=0.,same=False,holding=0,goal=None)
 unit=float(spec[s]['ctVal'])*float(spec[s]['ctMult']);step=unit*float(spec[s]['lotSz'])
 P=entry*(1+d*sl);Q=math.floor(500/P/step+1e-11)*step
 amt=Q*P;fin=0.;paid=[]
 assert float(spec[s]['minSz'])<=Q/unit<=float(spec[s]['maxMktSz']) and 0<amt<=500+1e-9
 def est(px):
  fill=px*(1-d*sl)
  return Q*(d*(fill-P)-fee*(P+fill))+fin
 if guard and est(target)<4:
  rec['why']='原目标净额不足4';return rec
 for j in range(begin,cancel):
  if j>=tm and not new:
   rec['why']='通知时未触价';return rec
  if (d<0 and q[j][2]>=entry) or (d>0 and q[j][3]<=entry):break
 else:return rec
 rec.update(u=j,qty=Q,nominal=amt,openfill=P,openfee=amt*fee)
 for t in range(j,end+1):
  _,o,h,l,c,vol=q[t]
  if t>j and t in R[s]:
   f=-d*Q*R[s][t]*mark[s][t-1][3];fin+=f;paid.append((t,f))
  if t==tm and j<tm:
   if not new:
    rec['changed']=True;px=o;why='保本通知后退出';break
   if not guard or est(new)>=4:
    target=new;rec['changed']=True
  adverse=l if d>0 else h
  good=h if d>0 else l
  okTP=(not guard or est(target)>=4)
  if t>j and d*(o-stop)<=0:why='止损';px=o;break
  if t>j and okTP and d*(o-target)>=0:why='近目标';px=target;break
  loss=d*(adverse-stop)<=0;profit=d*(good-target)>=0 and okTP
  amb=profit and (t==j or loss)
  if amb:rec['same']=True
  if loss and not (amb and best):why='止损';px=stop;break
  if profit and (t>j or best):why='近目标';px=target;break
  if t==end:px=c;why='到期';break
 net=est(px);slip=sl*Q*(entry+px);fees=Q*fee*(P+px*(1-d*sl));gross=d*Q*(px-entry)
 assert abs(gross-slip-fees+fin-net)<1e-7
 if why=='近目标' and guard:assert net>=4-1e-8
 rec.update(v=t,net=net,gross=gross,fees=fees,slip=slip,fund=fin,paid=paid,why=why,target=target,rawexit=px,holding=t-j+1)
 return rec
def batches(X,**kw):return [sim(x,**kw) for x in X]
def info(L):
 a=[z for z in L if z['u'] is not None]
 n=len(a);pnl=sum(x['net'] for x in a)
 return dict(N=len(L),n=n,T=sum(x['why']=='近目标' for x in a),S=sum(x['why']=='止损' for x in a),W=sum(x['net']>0 for x in a),pnl=pnl,avg=pnl/n if n else None,exp=pnl/len(L) if len(L) else None,fees=sum(x['fees'] for x in a),slip=sum(x['slip'] for x in a),fund=sum(x['fund'] for x in a),gross=sum(x['gross'] for x in a),amb=sum(x['same'] for x in a),pt=sum(x['why']=='近目标' and x['net']>=4 for x in a),chg=sum(x['changed'] for x in a))
def account(L):
 assert all(z['s']=='BTC' and z['sign']==-1 for z in L)
 balance=100.;peak=bottom=100.;dd=0.;total=0;overlap=0;blocked=0;finish=-1;head=100.;accepted=[]
 for z in sorted((z for z in L if z['u'] is not None),key=lambda z:(z['u'],z['post'])):
  u=z['u'];v=z['v']
  if u<=finish:overlap+=1;continue
  if balance<5+z['openfee']+500*.0006*z['cost']:blocked+=1;continue
  cash=balance-z['openfee'];pays=dict(z['paid']);qty=z['qty']
  for i in range(u,v+1):
   cash+=pays.get(i,0)
   for m in ([mark['BTC'][i][0]] if i>u else [])+([mark['BTC'][i][3]] if i<v else []):
    eq=cash+qty*(z['openfill']-m);head=min(head,eq-qty*m*(mm['BTC']+.0005*z['cost']))
    peak=max(peak,eq);bottom=min(bottom,eq);dd=max(dd,1-eq/peak)
  balance+=z['net'];peak=max(peak,balance);bottom=min(bottom,balance);dd=max(dd,1-balance/peak)
  total+=z['holding'];finish=v;accepted.append(z['k'])
 assert head>0 and abs(balance-100-sum(z['net']for z in L if z['k'] in accepted))<1e-7
 return dict(accepted=accepted,balance=balance,dd=dd,bottom=bottom,overlap=overlap,blocked=blocked,minutes=total)
if __name__=='__main__':
 for cost in [1,2]:
  for choice in ['原中点','平移0.8%','市价','近边','远边']:
   L=batches(S,choice=choice,cost=cost)
   print(cost,choice,{k:round(v,3) for k,v in info(L).items()}, {k:v for k,v in account(L).items() if k!='accepted'})
 for m in actions:
  for part in [A,S]:
   L=batches(part,mode=m);print(m,len(part),info(L)['pnl'],info(L)['chg'])
 for z in batches(A,mode='扩展十条'):
  if z['action']:print(z['k'],z['why'],round(sim(marks[z['k']])['net'],2),round(z['net'],2),z['changed'])
