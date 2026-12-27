from pathlib import Path
import difflib,sys
root=Path('peer')
(root/'out').mkdir(exist_ok=True)
def make(src,dst,fn):
 p=Path('guard',src);a=p.read_text('utf8');b=fn(a)
 assert b!=a
 for k,v in [(dst,b),(dst+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),p.as_posix(),'peer/'+dst)))]:
  f=root/k
  if '--write' in sys.argv:f.write_bytes(v.encode())
  assert f.read_bytes()==v.encode()
def engine(a):
 b=a.replace('[699].includes(d.span/DAY)','[699,15,25,28,29,30,31,22/24].includes(d.span/DAY)')
 key=' const n=++d.entries;'
 b=b.replace(key,""" if(dir===1){
  const status=d.filter(s,t,i,entry,q,goal,F,SL);
  if(status!=='pass')return status;
 }
"""+key,1)
 assert 'd.filter(' in b
 return b
for suffix in ['Base','Double']:make('longabcleanage'+suffix+'.mjs','rule'+suffix+'.mjs',engine)
def runner(a):
 b=a.replace("from './valid.mjs'","from '../guard/valid.mjs'").replace("from './abcleanage","from './rule")
 b=b.replace("const label=['winter',","const label=['carry','next','winter',")
 b=b.replace("if(label==='winter'){", """if(label==='carry'){
 assert(begin===dt('2025-01-01'));intervals.push(['carry',begin,dt('2026-12-01')]);
}else if(label==='next'){
 const start=dt('2026-12-26'),lo=start+20*H,hi=dt('2026-12-27')+18*H;
 for(const s of pairs){
  const p=read('peer/'+s.slice(0,3)+'.json'),b=x[s];
  assert(p.start===start&&p.end===hi&&p.warm.length===100);
  for(let j=0;j<100;j++){
   const t=lo+(j-100)*H,r=[t,...p.warm[j]];
   if(b.hour.has(t))assert.deepEqual(r,b.hour.get(t));
   b.hour.set(t,r);
  }
  for(let t=start;t<hi;t+=M){
   const k=(t-start)/M;
   for(const [field,arr] of [['m',p.m],['tick',p.deals]]){
    const row=[t,...arr[k]];
    if(b[field].has(t))assert.deepEqual(row,b[field].get(t));
    b[field].set(t,row);
   }
   if(t% (5*M)===4*M){
    const h=t-4*M,r=Array.from({length:5},(_,j)=>b.m.get(h+j*M));
    b.five.set(h,[h,r[0][1],Math.max(...r.map(i=>i[2])),Math.min(...r.map(i=>i[3])),r[4][4]]);
    b.v.set(h,[h,0,0,0,0,r.reduce((u,i)=>u+b.tick.get(i[0])[5],0)]);
   }
   if(t%H===59*M){
    const h=t-59*M,r=Array.from({length:60},(_,j)=>b.m.get(h+j*M));
    b.hour.set(h,[h,r[0][1],Math.max(...r.map(i=>i[2])),Math.min(...r.map(i=>i[3])),r[59][4]]);
   }
  }
  for(const [t,rate] of p.f)if(t>=lo){
   if(!funds.has(t))funds.set(t,[]);
   assert(!funds.get(t).some(r=>r.s===s));
   funds.get(t).push({s,rate,price:b.m.get(t-M)[4]});b.f.push([t,rate]);
  }
 }
 intervals.push(['next',lo,hi]);
}else if(label==='winter'){""",1)
 b=b.replace("Array.from('DVFLAT')","Array.from('AXYZPLNBTEJCWR')").replace("method:v.toUpperCase(),","method:'A',").replace('allGuard:v===\'U\'||v===\'Z\'','allGuard:false')
 b=b.replace('function build(n,ctx,lo,hi){',"""const tests=[];
function filter(ctx,id,n,s,t,i,entry,q,goal,f,sl){
 const bar=i.bar,kind=i.type.B,v=n[0],tap=kind==='tap',other=s===pairs[0]?pairs[1]:pairs[0];
 assert(bar<t&&['pullback','tap','retest'].includes(kind)&&q>0);
 const ret=k=>closed(k,bar)/closed(k,bar-H)-1;
 const self=ret(s),peer=ret(other),sync=self>0&&peer>0,lead=self>0&&self>=peer;
 const h=Math.floor(bar/H)*H;
 const high=Math.max(...Array.from({length:24},(_,j)=>x[s].hour.get(h-(j+1)*H)[2]));
 const target=(entry*(1+f)+goal/q)/((1-sl)*(1-f)),space=entry>=high||target<=high;
 function width(end){
  const rows=Array.from({length:30},(_,j)=>x[s].m.get(end-(j+1)*M));
  return Math.max(...rows.map(r=>r[2]))-Math.min(...rows.map(r=>r[3]));
 }
 const narrow=width(bar-5*M)<=width(bar-35*M);
 let status='pass';
 if(tap){
  if('CWR'.includes(v)&&!narrow)status='width';
  else if('JWR'.includes(v)&&!sync)status='peer';
  else if('JWR'.includes(v)&&!space)status='space';
 }else{
  if(v==='Z'||v==='X'&&s===pairs[0]||v==='Y'&&s===pairs[1])status='symbol';
  else if('PB'.includes(v)&&!sync)status='peer';
  else if(v==='L'&&!lead)status='lead';
  else if('NB'.includes(v)&&!space)status='space';
 }
 tests.push({...ctx,id,n,s,kind,bar:cn(bar),setup:cn(i.start.B),t:cn(t),entry,q,goal,self,peer,sync,lead,high,target,space,narrow,status});
 return status;
}
function build(n,ctx,lo,hi){""")
 b=b.replace(' return {n,v,e,d,meta:'," d.filter=(...args)=>filter(ctx,id,n,...args);\n return {n,v,e,d,meta:")
 b=b.replace("(v==='V'||v==='T')&&wave.arms.includes('V')","('ER'.includes(v)||'TJCW'.includes(v)&&wave.arms.includes('V'))")
 b=b.replace("e.finish(d,hi,label==='winter'?", "e.finish(d,hi,label==='carry'?'期末结算':label==='next'?'观察截止':label==='winter'?")
 b=b.replace("{\n const old=read('guard/out/'+label+'.json');","if(label!=='next'){\n const old=read(label==='carry'?'guard/carry/month.json':'guard/compare/'+label+'.json');")
 b=b.replace("'DEV'.includes(n[0])","'AT'.includes(n[0])").replace("const output={trials:","const output={tests,trials:").replace("path='guard/compare/'","path='peer/out/'")
 assert 'filter(ctx,id,n' in b and 'TJCW' in b
 return b
make('abSim.mjs','sim.mjs',runner)
print('PASS generated')
