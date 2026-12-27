from pathlib import Path
import difflib
def prepare(old,new,edits):
 a=Path(old).read_text('utf8')
 b=a
 for k,v in edits:
  assert b.count(k)==1,k
  b=b.replace(k,v)
 for dst,data in [(new,b),(new+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),old,new)))]:
  p=Path(dst)
  if not p.exists():p.write_bytes(data.encode())
  assert p.read_bytes()==data.encode()
engine="""
  else if(p.kind==='fast'&&['X','S','D'].includes(d.variant)){
   if(!p.firstR&&dir*(px/p.entry-1)>=p.dist){
    p.firstR=t;p.weak=t-p.since>H||dir*d.peerChange(s,t)<=0;
   }
   if(p.firstR&&t>p.firstR&&(d.variant==='X'||p.weak)){
    if(d.variant==='D'){
     const protect=rounded(p.entry*(1+dir*.5*p.dist),p.tick,dir>0);
     if(dir*(px-protect)>0&&dir*(protect-p.stop)>0){
      p.stop=protect;p.changed=t;p.protected=true;
     }
    }else if(quotes[s].trade&&fillExit(p,quotes[s].trade).net>=p.goal){
     exit(d,s,t,'提前止盈');
    }
   }
  }"""
for f in ['reference','A2']:
 prepare(f+'/analysis.mjs',f+'/engineR.mjs',[
 ("if(reason==='主动止盈')","if(reason==='主动止盈'||reason==='提前止盈')"),
 ('const trigger=dir>0?px:',"const trigger=(dir>0||(p.kind==='fast'&&d.variant==='J'))?px:"),
 ("else if(t-p.since>=12*H)exit(d,s,t,'持仓超时');","else if(t-p.since>=12*H)exit(d,s,t,'持仓超时');"+engine)])
a=Path('ref/study.mjs').read_text('utf8')
space="""
  const risk=Math.min(.02,Math.max(.008,2*a));
  const h=hr[s].slice(-96);
  const spans=Array.from({length:8},(_,j)=>{
   const rows=h.slice(12*j,12*j+12);
   assert(rows.length===12&&rows.at(-1)[0]+H<=t);
   return (Math.max(...rows.map(v=>v[2]))-Math.min(...rows.map(v=>v[3])))/rows[0][1];
  }).sort((u,v)=>u-v);
  const med=(spans[3]+spans[4])/2;
  // 96 completed quarters up to (and excluding) the signal quarter.
  const slab=Array.from({length:288},(_,j)=>x[s].five.get(t-Q-(288-j)*5*M));
  let barrier=null,clear=null;
  if(slab.every(Boolean)){
   assert(slab.at(-1)[0]+5*M===t-Q);
   const level=d>0?Math.max(...slab.map(row=>row[2])):Math.min(...slab.map(row=>row[3]));
   barrier=d*(level/i.close-1)/(risk*2);clear=!(barrier>0&&barrier<1);
  }
  Object.assign(item,{risk,capacity:med/(2*risk),room:med>=2*risk,barrier,clear});
  i.room=item.room;i.clear=item.clear;
"""
# Future-path diagnostics execute only after the account is closed.
diag="""
function peerChange(s,t){
 const peer=pairs.find(v=>v!==s),a=x[peer].m;
 return a.get(t-M)[4]/a.get(t-Q)[1]-1;
}
function audit(o,z,g,hi,e){
 const a=x[o.s],t=o.t,dir=g.d;
 const netAt=(u,fund)=>{
  const raw=u===hi?a.tick.get(u-M)[4]:a.tick.get(u)[1],fill=raw*(1-dir*e.SL);
  return o.q*(fill-o.fill)-o.fee-Math.abs(o.q)*fill*e.F+fund;
 };
 const r={...g,first:null,firstGoal:null,earlier:null,stay:null,goalNow:false,weak:null,peerBP:null,speed:null,hitAtExit:false};
 let fund=0,first=0,chosen=false,peak=0;
 for(let u=t+M;u<=z.t;u+=M){
  for(const f of funds.get(u)||[])if(f.s===o.s)fund-=o.q*f.rate*f.price;
  const mark=u===hi?a.m.get(u-M)[4]:a.m.get(u)[1];
  const move=dir*(mark/o.fill-1)/g.risk;
  const v=netAt(u,fund);
  peak=Math.max(move,peak);
  if(!first&&move>=1){
   first=u;r.first=cn(u);r.speed=(u-t)/M;r.peerBP=dir*peerChange(o.s,u)*1e4;
   r.weak=r.speed>60||r.peerBP<=0;r.goalNow=v>=o.goal;
   r.firstNet=v;r.stay=(z.t-u)/M;r.hitAtExit=u===z.t;
  }
  if(first&&u<z.t&&v>=o.goal&&!r.firstGoal)r.firstGoal=cn(u);
  if(first&&u===first+M&&u<z.t)r.nextNet=v;
  if(first&&u>first&&u<z.t&&v>=o.goal&&!chosen){
   chosen=true;r.earlier=cn(u);r.early=v;
  }
 }
 near(netAt(z.t,fund),z.net);near(fund,z.fund);
 r.peakR=peak;r.early??=z.net;r.weakCash=r.weak?r.early:z.net;
 r.earlyDelta=r.early-z.net;r.weakDelta=r.weakCash-z.net;
 return r;
}
"""
prepare('ref/study.mjs','replay.mjs',[
 ("'./reference/analysis.mjs'","'./reference/engineR.mjs'"),("'./A2/analysis.mjs'","'./A2/engineR.mjs'"),
 ("['july','august'","['june24','july','august'"),("label!=='july'","label!=='june24'"),
 ("['A','E','W','T','N','H']","['A','S','X','D','J','B','K']"),
 ('  assert(!registry.has(k));',space+'  assert(!registry.has(k));'),
 ("if(v==='A'||v==='T')return orig;","if(v!=='B'&&v!=='K')return orig;"),
 (next(r for r in a.splitlines() if 'const pass=' in r),"   const pass=v==='B'?i.room:i.clear!==false;"),
 ("d.noTrail=v==='T';","d.variant=v;d.peerChange=peerChange;"),
 (a[a.index('// Isolated exit audit'):a.index('function record')],diag),
 ("if(z.reason==='主动止盈')","if(z.reason==='主动止盈'||z.reason==='提前止盈')"),
 (a[a.index("   assert(fact&&"):a.index('  local.push(')],"""   assert(fact&&(v!=='B'||fact.room)&&(v!=='K'||fact.clear!==false));
  }
  const extra=o.reason==='fast'&&(v==='A')?audit(o,z,fact,hi,e):{};
"""),
 ("tp:local.filter(z=>z.why==='主动止盈').length","tp:local.filter(z=>z.why==='主动止盈').length,earlier:local.filter(z=>z.why==='提前止盈').length")
])
print('PASS generated three replay files and diffs')
