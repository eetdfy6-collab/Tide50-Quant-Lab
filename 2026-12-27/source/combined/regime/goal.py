from pathlib import Path
import sys
base=Path('regime/audit.py').read_text('utf8')
exec(compile(base[:base.index('counter=Counter()')],'regime/audit.py','exec'))
raw=read(out/'drop.json');b=read(out/'stress/carry.json');cfg=read(out/'remove.json')
z=defaultdict(list);notes=[]
for r in raw['trades']:
 if 'O' in r['n']:assert r['signal'][:10]!=cfg[r['n'][0]]
 z[r['n']].append(r)
for a in raw['accounts']:
 n=a['n'];check(a,z[n])
 if 'O' not in n:
  assert [r for r in b['trades'] if r['n']==n]==z[n]
 else:
  old=next(r for r in b['accounts'] if r['n']==n.replace('O',''))
  notes.append(dict(版本=old['n'],去掉信号日=cfg[n[0]],原期末=old['eq'],新期末=a['eq'],变化=a['eq']-old['eq'],最低=a['low'],原回撤=old['dd'],新回撤=a['dd'],交易数=a['count'],盈利=a['win']))
export('最佳日缺席',notes)
rows=[]
for nm in ['y23','y24','years','carry','recent']:
 data=read(out/'out'/(nm+'.json'))
 for r in data['trades']:
  if r['n'] not in ('P','U') or r['g'] not in ('y23','y24','y25','y26','carry','recent'):continue
  s=r['s'];m,tape,rates,_=bars[s];t=idx(r['entry']);u=idx(r['exit']);d=r['d'];q=r['q']
  minutes=np.arange(t+1,u);f=.0005;sl=.0006
  trigger=r['take'];target=.8*r['margin']
  level=d*(m[minutes,0]-trigger)>=0;fund=np.zeros(len(minutes))
  for k in range(t-t%480+480,u,480):fund[k-t-1]=-q*rates[k]*m[k-1,3]
  fill=tape[minutes,0]*(1-d*sl)
  net=q*(fill-r['entryPrice'])-abs(q)*f*(r['entryPrice']+fill)+np.cumsum(fund)
  assert not (level&(net>=r['goal'])).any()
  hit=np.where(level&(target<=net)&(net<4))[0]
  jj=int(hit[0]) if len(hit) else None
  rows.append(dict(窗口=r['g'],方案=r['n'],信号=r['signal'],币=s,方向=d,保证金=r['margin'],最低门槛=r['goal'],原止盈价=trigger,百分之八十=target,时间=on(minutes[jj]) if jj is not None else '',受影响=int(jj is not None),当时模拟净额=float(net[jj]) if jj is not None else None,最终退出=r['why'],最终净额=r['net']))
export('净额门槛复核',rows)
print('PASS gate and omissions',len(rows),len(notes),len(raw['trades']))
