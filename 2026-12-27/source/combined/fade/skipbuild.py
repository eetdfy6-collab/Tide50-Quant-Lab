from data import *
(dest/'skip').mkdir(exist_ok=True)
p=dest/'sim.mjs';a=p.read_text('utf8')
b=a.replace("['','A','T','V','P','D','B']","['','C','G']")
b=b.replace("function pass(ctx", """let pool=[];
function refresh(lo,hi){
 pool=[];
 const m=x.ETHUSDT.m;
 for(let j=lo+315*M;j+180*M<hi;j+=Q){
  if(pool.length&&j-pool.at(-1).j<180*M)continue;
  let low=Infinity;
  for(let k=j-315*M;k<j-15*M;k+=M)low=Math.min(low,m.get(k)[3]);
  if(m.get(j-M)[4]>=low)continue;
  pool.push({j,down:Number(m.get(j+180*M)[1]<m.get(j+6*M)[1])});
 }
}
function pass(ctx""").replace(" const yes=v==='U'||normal&&z.d96*dir>=0;", """ let yes=v==='U'||normal&&z.d96*dir>=0;
 if(kind==='fast'){
  assert(dir===-1&&s==='ETHUSDT');
  const hist=pool.filter(p=>p.j+180*M<t&&p.j>=t-43200*M);
  const lower=hist.reduce((s,p)=>s+p.down,0);
  if(n[1]==='C'||n[1]==='G'&&hist.length>=10&&2*lower<=hist.length)yes=false;
  Object.assign(z={...z},{priorN:hist.length,lower});
 }""").replace('const z=environment(s,t),v=n[0]','let z=environment(s,t),v=n[0]')
b=b.replace("function trial(g,lo,hi){","function trial(g,lo,hi){\n refresh(lo,hi);")
b=b.replace("if(label!=='winter'){\n const old=read('regime/stress/'","{\n const old=read('fade/out/'").replace("path='fade/out/'","path='fade/skip/'")
assert b.count('refresh(')==2 and "path='fade/skip/'" in b and "let z=environment" in b
q=dest/'skip.mjs'
emit(q,b.encode());emit(dest/'skip.mjs.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),p.as_posix(),q.as_posix())).encode())
print('PASS skip engine and patch')
