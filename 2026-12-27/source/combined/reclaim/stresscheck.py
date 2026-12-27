from pathlib import Path
import sys
src=Path('reclaim/audit.py').read_text('utf8')
exec(compile(src[:src.index('notes=[];raw=')],'reclaim/audit.py','exec'))
cfg=read(out/'plan.json')
stats=[];ledger=[];validated=0
for g in ['recent','y23','y24','carry']:
 d=read(out/'stress'/(g+'.json'));ref=read(out/'out'/(g+'.json'))
 for k in ['trades','accounts']:
  for name in ('B','B2','U','U2','M','M2'):
   assert [i for i in d[k] if i['n']==name]==[i for i in ref[k] if i['n']==name]
 ac={a['n']:a for a in d['accounts']};by=defaultdict(list)
 for r in d['trades']:by[r['n']].append(r)
 for n,a in ac.items():
  suffix='2' if n.endswith('2') else '';variant=n.rstrip('2');opts=cfg[variant]
  orig=opts['rule']+suffix
  z=by[n]
  if orig!=n:check(a,z)
  for r in z:
   if r['s']=='ETHUSDT' and r['d']==-1 and r['type'] in ('fast','breakout'):
    assert r['signal'] not in opts.get('exclude',[])
   assert idx(r['entry']) not in zeros[r['s']] and idx(r['exit']) not in zeros[r['s']]
   if r['why'] not in ('收回前低','延后退出'):continue
   assert fast(r) and r['signal']!=opts.get('skip')
   allowed=[5] if n.startswith('U') else [5,10,15]
   if opts.get('late'):
    assert r['why']=='延后退出' and first(r,allowed)[1]==idx(r['exit'])-1
   else:
    assert r['why']=='收回前低'
    assert idx(r['exit'])-idx(r['signal'])-1 in allowed
    assert min(em[idx(r['exit'])-2,3],em[idx(r['exit']),0])>=edge(r)
   near(price(r,idx(r['exit'])),r['net']);validated+=1
  row=dict(区间=g,代码=n,对照=orig,行动='晚一分钟' if 'late' in opts else '关闭一次退出' if 'skip' in opts else '去新增' if 'exclude' in opts else '原样',时间=opts.get('skip',' / '.join(opts.get('exclude',[]))),期末=a['eq'],差额=a['eq']-ac[orig]['eq'],相对B=a['eq']-ac['B'+suffix]['eq'],最大回撤=a['dd'],最低权益=a['low'],笔数=a['count'],盈利=a['win'],提前退出=sum(i['why'] in ('收回前低','延后退出') for i in z))
  stats.append(row);ledger.extend(z)
 print('PASS stress',g,len(ac),len(d['trades']),flush=True)
assert len(stats)==94
export('延迟与漏单',stats)
print('PASS stress checks',len(stats),len(ledger),validated)
