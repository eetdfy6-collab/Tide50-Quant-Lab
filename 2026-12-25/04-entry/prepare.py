"""Build a local offline experiment from the previous verified research snapshot."""
from pathlib import Path
import hashlib,sys,difflib,os
os.chdir(Path(__file__).resolve().parent)
out=Path('core')
out.mkdir(exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def write(f,b):
 p=Path(f);p.parent.mkdir(exist_ok=True,parents=True)
 if not p.exists():p.write_bytes(b)
 assert p.read_bytes()==b,p
if len(sys.argv)>1:
 src=Path(sys.argv[1])
 m=dict((k,h) for h,k in (line.split('  ',1) for line in (src/'SHA256SUMS').read_text(encoding='utf8').splitlines()))
 for k,h in m.items():
  if k.startswith(('source/bundle/inputs/','source/bundle/forward/','source/bundle/holdout/')) or k in ['source/bundle/protocol.md','source/bundle/data.mjs','source/bundle/sim.mjs','source/adaptive.mjs','source/candidate.mjs','leverage.csv','fills.csv']:
   b=(src/k).read_bytes()
   assert sha(b)==h,k
   write(out/k.removeprefix('source/bundle/').removeprefix('source/'),b)
s=(out/'sim.mjs').read_text(encoding='utf8')
original=s
def patch(a,b):
 global s
 assert s.count(a)==1,a
 s=s.replace(a,b)
patch("import {pairs,M,H,Q,x,lots,tiers,cn,funds} from './data.mjs';","import {pairs,M,H,Q,x,lots,tiers,cn,funds} from './inputs.mjs';\nimport {offersAt} from './core/candidate.mjs';")
patch("export function simulate(id,lo,hi,mode='fixed',cost=1,delay=1){","""export function simulate(id,lo,hi,lev,feeBp=5,slipBp=6,delay=1){
 assert('ABCDEFG'.includes(id)&&[30,100].includes(lev));
 const guard='BDE'.includes(id), invalidate='CDE'.includes(id);
 const exitMap=new Map();""")
patch("const fee=.0005*cost,sl=.0006*cost,cap=mode==='fixed'?2:1;","const fee=feeBp/10000,sl=slipBp/10000,cap=2;")
patch(" const base=id==='A0',scaled=mode==='risk'||mode==='relative';"," const base=true;let guards=new Set(), invalidated=0;")
patch('const pos=new Map(),','const queue=new Map(),pos=new Map(),')
patch('if(!pos.size&&!want.length)','if(!pos.size&&!want.length&&!queue.size)')
patch('if(!pos.size&&!allow)','if(!pos.size&&!allow&&!queue.size)')
patch('const trigger=d>0?m:',"const trigger=(d>0||id==='F')?m:")
patch("    if(d*(m-p.stop)<=0)", """    // Only newly closed quarter-hours whose entire duration follows the fill.
    if(invalidate&&p.kind!=='wait'&&p.kind!=='pullback'&&t===bar&&bar-Q>=p.time){
     p.backs=d*(i.close-p.edge)<0?p.backs+1:0;
    }
    if(d*(m-p.stop)<=0)""")
patch("    else if(base&&bar>p.time", """    else if(invalidate&&p.backs>=2&&t===bar&&n<=0){close(p,raw,t,'FAIL');invalidated++}
    else if(base&&bar>p.time""")
old=s[s.index('  if(allow)for(const s of want){'):s.index('   if(Math.abs(px/i.close-1)')]
patch(old,"""  const offers=offersAt({t,queue,marks:x,indicators:ind,held:pos,used,candidates:allow?want:[],delay,mode:id});
  for(const s of pairs){
   if(!offers.has(s)||pos.has(s))continue;
   if(pos.size>=cap){blocked.add(s+bar);continue}
   const i=offers.get(s),d=i.code[id],r=lots[s],px=x[s].m.get(t)[1],raw=x[s].tick.get(t)[1];
   const kind=i.type[id],edge=i.edges[id];
   if(guard&&(kind==='breakout'||kind==='fast')&&(d*(px-edge)<=0||d*(px-i.close)>.5*i.atr)){
    guards.add(s+i.bar);continue;
   }
""")
patch('2*i.atr/i.close','2*i.atr/sig.get(i.bar)[s].close')
patch('const budget=scaled?Math.min(500,.01*eq/(dist+.0022)):500;', 'const budget=.05*eq*lev;')
patch('eq-gross/100<N/100','eq-gross/lev<N/lev')
patch('const p={s,d,q,N,time:t','const p={s,d,q,N,backs:0,edge,before:eq,time:t')
patch("goal:mode==='relative'?N*.008:4","goal:Math.max(4,.8*N/lev)")
patch("margin:p.N/100","margin:p.N/lev,before:p.before,edge:p.edge")
patch('signal:bar,kind:i.type[id]','signal:i.bar,kind:i.type[id]')
patch('used[s]=bar;','used[s]=i.bar;')
patch('const stat={id,mode,cost,delay,','const stat={id,lev,feeBp,slipBp,delay,guards:guards.size,invalidated,')
patch(' const exitMap=new Map();','')
patch(' if(!breach){\n  fund(hi);',""" if(!breach){
  fund(hi);""")
patch('ABCDEFG','ABCDEFGHIJ')
patch("guard='BDE'", "guard='BDEHJ'")
write('engine.mjs',s.encode())
write('engine.diff',''.join(difflib.unified_diff(original.splitlines(True),s.splitlines(True),'core/sim.mjs','engine.mjs')).encode())
print('PASS core',len(list(out.rglob('*'))),sha(original.encode()),sha(s.encode()))
