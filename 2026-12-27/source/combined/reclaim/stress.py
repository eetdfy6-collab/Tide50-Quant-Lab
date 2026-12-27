from pathlib import Path
import sys,json,difflib
root=Path('reclaim')
(root/'stress').mkdir(exist_ok=True)
def save(p,b):
 p=root/p
 if '--write' in sys.argv and not p.exists():p.write_bytes(b.encode())
 assert p.read_bytes()==b.encode()
def emit(n,new,b):
 a=(root/n).read_text('utf8');assert a!=b
 save(new,b)
 save(new+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),'reclaim/'+n,'reclaim/'+new)))
records=json.loads((root/'out/carry.json').read_bytes())['trades']
times=sorted({i['signal'] for i in records if i['n'][0] in 'UM' and i['why']=='收回前低'})
def events(n):
 return {i['signal'] for i in records if i['n']==n and i['s']=='ETHUSDT' and i['d']==-1 and i['type'] in ('fast','breakout')}
add=sorted(events('M')-events('B'));assert len(add)==2
cfg={n:{'rule':n} for n in 'BUM'}
for n in 'UM':
 cfg[n+'L']={'rule':n,'late':True}
 for j,stamp in enumerate(times):cfg[n+'O'+str(j)+'a']={'rule':n,'skip':stamp}
for n in 'BUM':
 for mask,exclude in [('X',add[:1]),('Y',add[1:]),('Z',add)]:cfg[n+mask]={'rule':n,'exclude':exclude}
save('plan.json',json.dumps(cfg,ensure_ascii=False,indent=1))
for n in ['Base.mjs','Double.mjs']:
 a=(root/('short'+n)).read_text('utf8')
 a=a.replace(" const n=++d.entries;",""" if(s==='ETHUSDT'&&dir===-1&&(kind==='fast'||kind==='breakout')&&d.banned.includes(i.bar)){
  d.used[s]=i.bar;return '未成交';
 }
 const n=++d.entries;""",1)
 a=a.replace("  else if(s==='ETHUSDT'&&dir===-1&&p.kind==='fast'&&'MU'.includes(d.path)&&","""  else if(p.due===t)exit(d,s,t,'延后退出');
  else if(s==='ETHUSDT'&&dir===-1&&p.kind==='fast'&&'MU'.includes(d.path)&&p.signal!==d.ignore&&""")
 a=a.replace("if(lastClose>=p.edge&&px>=p.edge)exit(d,s,t,'收回前低');","""if(lastClose>=p.edge&&px>=p.edge){
    if(d.late)p.due=t+M;else exit(d,s,t,'收回前低');
   }""")
 assert 'p.due=' in a and 'd.banned' in a
 emit('short'+n,'extra'+n,a)
s=(root/'short.mjs').read_text('utf8').replace("from './short","from './extra")
s=s[:s.index('const days=')]+"""const planSet=read('reclaim/plan.json');
const runs=Object.keys(planSet).filter(n=>label==='carry'||n.length===1||n.endsWith('L')).flatMap(n=>[n,n+'2']);
"""+s[s.index('const band='):]
s=s.replace(' d.path=v;d.burst=burst;',""" const item=planSet[n.endsWith('2')?n.slice(0,-1):n];
 d.late=item.late;d.ignore=item.skip?stamp(item.skip):null;
 d.banned=(item.exclude||[]).map(stamp);
 d.path=v;d.burst=burst;""")
s=s.replace("const old=read('peer/short/'","const old=read('reclaim/out/'").replace("['A','B','A2','B2','D','D2','G','G2']","['B','B2','U','U2','M','M2']").replace("path='reclaim/out/'","path='reclaim/stress/'")
assert 'planSet' in s and 'd.banned' in s and 'extraDouble' in s
emit('short.mjs','extra.mjs',s)
print('PASS stress plan',len(times),len(add),len(cfg))
