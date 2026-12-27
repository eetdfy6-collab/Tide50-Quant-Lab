from pathlib import Path
import sys
p=Path('fade/audit.py').read_text('utf8')
exec(compile(p[:p.index('records=[];')],'fade/audit.py','exec'))
counters=Counter();details=[];review=[];impact=[]
hours={'H':60,'J':180,'K':360,'X':180}
for nm in (['winter'] if winter else ['carry','years','y23','y24','recent','month','next']):
 z=read(out/'time'/(nm+'.json'));ref=read(out/'out'/(nm+'.json'))
 for tag in ['accounts','trades']:
  for n in ['U','L','U2','L2']:
   b=[i for i in ref[tag] if i['n']==n]
   assert b==[i for i in z[tag]if i['n']==n]
   counters[tag]+=len(b)
 by=defaultdict(list)
 c={(i['id'],i['signal']):i for i in z['checks']}
 assert len(c)==len(z['checks'])
 for r in z['trades']:
  key=r['id'],r['signal'];v=r['n'].rstrip('2')[1:]
  by[r['id']].append(r);tr.append(r)
  j=idx(r['entry']);u=idx(r['exit']);t=idx(r['signal'])
  step=.001 if r['s']=='ETHUSDT' else .0001
  near(abs(r['q']),step*math.floor(5*r['eq']/(r['entryPrice']*step)+1e-10))
  near(r['goal'],max(4,.8*r['margin']));near(r['fixed'],5*r['net']/r['margin'])
  if r['type']!='fast' or not v:
   assert r['why'] not in ['时间失效','延迟失效'];continue
  assert r['s']=='ETHUSDT' and r['d']==-1
  target=t+hours[v]+1
  if u<target or u==target and r['why']!='时间失效':
   assert key not in c
   continue
  i=c.pop(key);assert target==idx(i['at'])
  near(i['entry'],r['entryPrice']);near(i['close'],em[target-2,3]);near(i['now'],em[target,0]);near(i['net'],calc(r,target))
  ok=min(i['close'],i['now'])>=r['entryPrice'] and i['net']<0
  assert ok==i['fail']
  if ok:
   assert u==target+int(v=='X')
   if v!='X':assert r['why']=='时间失效'
  else:assert r['why'] not in ('时间失效','延迟失效')
  details.append({**i,'实际退出':r['exit'],'实际原因':r['why'],'实际净额':r['net']})
 assert not c
 for a in z['accounts']:
  b=by[a['id']];check(a,b);ac.append(a)
  assert a['held']+a['dual']==sum(idx(i['exit'])-idx(i['entry']) for i in b)
  a.update(持仓百分比=100*a['held']/a['samples'],双仓百分比=100*a['dual']/a['samples'],胜率=100*a['win']/a['count'] if a['count'] else None,均额=a['net']/a['count'] if a['count'] else None)
  if a['g']=='carry':month_curve(a,b)
  n=a['n'];variant=n.rstrip('2')[1:]
  if variant or a['g'] not in ('y23','y24','y25','y26','recent','carry','early22','winter'):continue
  for r in b:
   if r['type']!='fast':continue
   t=idx(r['signal']);u=idx(r['exit'])
   for v,h in hours.items():
    decision=t+h+1;at=decision+int(v=='X')
    if at>=u:continue
    net=calc(r,at);refnet=calc(r,decision);mark=em[decision,0];close=em[decision-2,3]
    fail=refnet<0 and min(mark,close)>=r['entryPrice']
    review.append({k:r[k] for k in ('g','n','id','signal','entry','exit','why','net','fixed')}|dict(规则=v,检查=on(decision),执行=on(at),触发=int(fail),入场价=r['entryPrice'],收盘=close,执行前标记=mark,决策净额=refnet,如退出净额=net,同仓变化=net-r['net'],等额变化=5*(net-r['net'])/r['margin']))
 def index(arr):
  b={(r['signal'],r['s'],r['type'],r['d'],r['setup']):r for r in arr};assert len(b)==len(arr);return b
 for a in z['accounts']:
  n=a['n'];v=n.rstrip('2')[1:]
  if not v or a['g']=='month':continue
  x=index(by[a['id'].replace('_'+n,'_'+n[0]+n[2:])]);y=index(by[a['id']]);total=0
  for key in sorted(set(x)|set(y)):
   b=x.get(key);r=y.get(key)
   cat='新增' if not b else '跳过' if not r else '提前退出' if r['why'] in ('时间失效','延迟失效') else '同进同出' if (b['entry'],b['exit'])==(r['entry'],r['exit']) else '其他变时'
   old=b['net']if b else 0;new=r['net']if r else 0;total+=new-old
   impact.append(dict(段=a['g'],版本=n,信号=key[0],币=key[1],类型=key[2],分类=cat,原净额=old,新净额=new,变化=new-old,等额变化=(r['fixed']if r else 0)-(b['fixed']if b else 0)))
  near(total,a['net']-sum(r['net'] for r in x.values()))
 print('PASS time audit',nm,len(z['accounts']),len(z['checks']),flush=True)
prefix='额外时间' if winter else '时间'
for name,rs in [('交易',tr),('账户',ac),('复核',details),('原单',review),('换单',impact),('连续月末',monthly)]:
 if rs:export(prefix+name,rs)
print('PASS time balances',len(ac),len(tr),len(details),dict(counters))
