from tickaudit import *
def create():
 q=load('external');ev={};db={k+s:load(k+s) for k in ['new','extra']for s in ['BTC','ETH']}
 for t in q['trades']:
  if t['n'] not in ['LGguard','LGguard2']:continue
  s=t['s'][:3];a=db[('extra' if t['g']=='external'else 'new')+s];start=ts('2022-08-08' if t['g']=='external'else'2022-08-31')
  for gap in [.005,.0025]:
   lim=t['stop']*(1-t['d']*gap)
   for tm in range(ts(t['entry']),ts(t['exit']),M):
    v=a['d'][(tm-start)//M]
    if t['d']*(v[1 if t['d']==-1 else 2]-lim)>0:continue
    k=t['s']+'_'+str(tm);ev.setdefault(k,dict(date=cn(tm)[:16],s=s,t=tm,bar=[tm]+v,hits=[]))['hits'].append(dict(g=t['g'],n=t['n'],signal=t['signal'],why=t['why'],buffer=gap,lim=lim,exit=t['exit'],stop=t['stop']))
    break
 (p/'events_external.json').write_text(json.dumps(ev,ensure_ascii=False),encoding='utf8')
 return ev
if __name__=='__main__':
 e=create()
 if '--get'in sys.argv:
  from tickget import get
  for a in e.values():get(a['s'],a['date'][:10])
