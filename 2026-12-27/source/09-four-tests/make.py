from pathlib import Path
from hashlib import sha256
import difflib
def replace(a,k,v):
 assert a.count(k)==1,k
 return a.replace(k,v)
def patch(old,new,edits):
 a=Path(old).read_text('utf8');b=a
 for k,v in edits:b=replace(b,k,v)
 for f,text in [(new,b),(new+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),old,new)))]:
  file=Path(f)
  if not file.exists():file.write_bytes(text.encode())
  assert file.read_bytes()==text.encode(),f
 print(new,len(b.encode()),sha256(b.encode()).hexdigest()[:16])
patch('lab/src/inputs.mjs','lab/src/p0input.mjs',[
 ("const june24=process.argv.includes('--june24')","const may24=process.argv.includes('--may24'),june24=may24||process.argv.includes('--june24')"),
 ("begin=june24?", "begin=may24?Date.parse('2024-05-01T00:00:00+08:00'):june24?"),
 ("until=june24?", "until=may24?Date.parse('2024-06-01T00:00:00+08:00'):june24?"),
 ("path.resolve(june24?", "path.resolve(may24?'may24':june24?")])
closing="""
 if((d.variant==='H'&&reason==='主动止盈')||(d.variant==='G'&&reason==='提前止盈')){
  d.cool[s+'_'+p.d]=t;
 }
"""
entry="""
 const stamp=d.cool[s+'_'+dir];
 if(stamp&&i.bar-SPAN<stamp){
  ok(['G','H'].includes(d.variant));
  d.blocks[s+'_'+i.bar]={s,dir,stamp,signal:i.bar,at:t,kind};
  return '旧确认线';
 }
"""
momentum="""
  else if(p.kind==='fast'&&['X','G','T','M'].includes(d.variant)){
   if(!p.firstR&&dir*(px/p.entry-1)>=p.dist){
     p.firstR=t;
     p.decision=['T','M'].includes(d.variant)?Math.ceil(t/(5*M))*5*M+5*M+M:t+M;
   }
   if(p.firstR&&t>=p.decision){
    if(t===p.decision){
     const test=['T','M'].includes(d.variant);
     p.weak=!test||d.testWeak(s,p,t);
     d.decisions.push({s,entry:p.since,signal:p.signal,first:p.firstR,at:t,weak:p.weak});
    }
    if((d.variant!=='M'||p.weak)&&quotes[s].trade&&fillExit(p,quotes[s].trade).net>=p.goal){
     exit(d,s,t,'提前止盈');
    }
   }
  }"""
delay="""
  const w=d.deferred[s];
  if(w&&t===w.due){
   const a=w.i,dir=a.code.B,edge=a.edges.B;
   const last=d.closedPrice(s,t-M),px=quotes[s].price;
   const floor=d.variant==='L'?edge:a.extreme;
   const held=dir*(last-edge)>0;
   const event={s,signal:a.bar,at:t,level:floor,dir,edge,close:last,px};
   delete d.deferred[s];
   if((i.bar>a.bar&&i.code.B)||d.positions[s]||offers.has(s)||queue.has(s))event.reason='conflict';
   else if(!held)event.reason='lost';
   else if(dir*(last-floor)<=0){
    if(t<a.bar+SPAN+M){
     d.deferred[s]={i:a,due:t+5*M};event.reason='watch';
    }else event.reason='expired';
   }
   else if(dir*(px-floor)<=0||dir*(px-last)>.5*a.atr)event.reason='drift';
   else{
    event.reason=enter(d,s,t,{...a,close:last,reference:last},rules[s]);
    if(event.reason==='管理持仓')event.reason='fill';
   }
   d.delayLog.push(event);
  }
  if(offers.has(s)&&!d.positions[s]){
   const a=offers.get(s);
   if(['L','Y'].includes(d.variant)&&a.type.B==='retest'&&a.origin==='fast'){
    if(!d.deferred[s]){
     ok(t<=a.bar+4*M&&a.extreme>0);
     d.deferred[s]={i:a,due:a.bar+6*M};
    }
   }else d.status[s]=enter(d,s,t,a,rules[s]);
  }
"""
for folder in ['reference','A2']:
 original=folder+'/engineR.mjs'
 v=Path(original).read_text('utf8')
 patch(original,folder+'/p0engine.mjs',[
  ('[15,28,29,30,31]', '[10,15,28,29,30,31]'),
  (' delete d.positions[s];note(d,t,s+',closing+' delete d.positions[s];note(d,t,s+'),
  (" if((kind==='breakout'",entry+" if((kind==='breakout'"),
  (v[v.index("  else if(p.kind==='fast'&&['X'"):v.index('\n }\n mark(d,t);',v.index("  else if(p.kind==='fast'&&['X'"))],momentum),
  ("  if(offers.has(s)&&!d.positions[s])d.status[s]=enter(d,s,t,offers.get(s),rules[s]);",delay)])
quality="""
  if(i.origin==='fast'&&i.type.B==='retest'){
   const edge=i.edges.B,from=i.start.B;
   let a=0,b=0,vol=0,kept=0,avg=0,count=0;
   assert(from<t&&from>=lo&&t-from<=4*Q);
   for(let u=from;u<t;u+=M){
    const m=x[s].m.get(u),c=x[s].tick.get(u);assert(m[0]===u&&c[0]===u&&m[0]+M<=t&&c[5]>=0);
    const keep=d*(m[4]-edge)>0;
    a+=c[5]*m[4];b+=m[4];vol+=c[5];kept+=keep?c[5]:0;avg+=+keep;count++;
   }
   assert(vol>0);
   const last=plans[s].rows.at(-1);
   i.extreme=last[d>0?2:3];
   i.passQ=3*kept>=2*vol&&d*(i.close-a/vol)>0;
   i.passU=3*avg>=2*count&&d*(i.close-b/count)>0;
   data.quality.push({...ctx,k:key(s,t),s,d,from:cn(from),signal:cn(t),edge,atr:i.atr,extreme:i.extreme,close:i.close,minutes:count,kept:kept/vol,clock:avg/count,weighted:a/vol,flat:b/count,passQ:i.passQ,passU:i.passU});
  }
"""
extra="""
const closed=(s,t)=>{const row=x[s].m.get(t-M);assert(row&&row[0]+M===t);return row[4]};
function testWeak(s,p,t){
 const c=t-M,start=c-5*M;
 assert(start%(5*M)===0&&start>=p.firstR&&start-p.firstR<5*M);
 const close=closed(s,c),open=x[s].m.get(start)[1];
 return p.d*(close-open)<=0||p.d*(close/p.entry-1)<p.dist;
}
"""
audit="""
 const deltas={first:r.first,weak5:null,at5:null,atNet:null,canT:null,onT:z.net,onM:z.net};
 if(first){
  const at=Math.ceil(first/(5*M))*5*M+6*M;
  if(at<z.t){
   const weak=testWeak(o.s,{d:dir,firstR:first,dist:g.risk,entry:o.fill},at);
   deltas.at5=cn(at);deltas.weak5=weak;
   let fd=0;
   for(let u=t+M;u<z.t;u+=M){
    for(const f of funds.get(u)||[])if(f.s===o.s)fd-=o.q*f.rate*f.price;
    if(u<at)continue;
    const cash=netAt(u,fd);
    if(u===at)deltas.atNet=cash;
    if(cash>=o.goal){
     deltas.canT=cn(u);deltas.onT=cash;if(weak)deltas.onM=cash;break;
    }
   }
  }
 }
 data.mom.push({g:g.g,start:g.start,n:e.F===.0005?'A':'A2',k:g.k,...deltas,net:z.net,why:z.reason,onX:r.early});
"""
events="""
 for(const r of Object.values(d.blocks))data.blocks.push({...meta,...r,stamp:cn(r.stamp),at:cn(r.at),signal:cn(r.signal)});
 for(const r of d.delayLog){
  if(r.reason==='fill')assert(local.some(z=>z.s===r.s&&z.signal===cn(r.signal)&&z.entry===cn(r.at)&&z.origin==='fast'));
  data.delayed.push({...meta,...r,at:cn(r.at),signal:cn(r.signal)});
 }
 for(const r of d.decisions)data.choices.push({...meta,...r,entry:cn(r.entry),first:cn(r.first),at:cn(r.at),signal:cn(r.signal)});
"""
finish="""
if(label!=='may24'){
 const b=read('ref/branch-'+label+'.json'),old=read('ref/'+label+'.json');
 for(const n of ['A','F','R','X','A2','F2','R2','X2']){
  const ref=n.startsWith('X')?old:b;
  const pick=r=>r.n===n&&r.g!=='last';
  const slim=r=>n.startsWith('X')?(({origin,...left})=>left)(r):r;
  assert.deepEqual(data.accounts.filter(pick),ref.accounts.filter(pick));
  assert.deepEqual(data.trades.filter(pick).map(slim),ref.trades.filter(pick));
  data.matched+=ref.accounts.filter(pick).length;
  data.matchedTrades+=ref.trades.filter(pick).length;
 }
}
delete data.regimes;delete data.gates;
const raw=JSON.stringify(data),path='runs/'+label+'.json';
if(!fs.existsSync(path)&&process.argv.includes('--save'))fs.writeFileSync(path,raw,{flag:'wx'});
assert(fs.readFileSync(path,'utf8')===raw);
console.log('PASS',label,intervals.length,'periods',data.accounts.length,'accounts',data.trades.length,'trades',data.quality.length,'fast retest candidates',data.matched,'baselines',data.matchedTrades,'matched trades');
"""
p=Path('branch.mjs').read_text('utf8')
patch('branch.mjs','p0.mjs',[
 ('./lab/src/inputs.mjs','./lab/src/p0input.mjs'),('./reference/engineR.mjs','./reference/p0engine.mjs'),('./A2/engineR.mjs','./A2/p0engine.mjs'),
 ("const label=['june24'", "const label=['may24','june24'"),
 ('const data={accounts:', 'const data={quality:[],blocks:[],delayed:[],choices:[],mom:[],accounts:'),
 ("const runs=['A','F','C','R']", """if(label==='main'){
  assert(until>=dt('2026-12-26'));
  intervals.push(['last',dt('2026-12-16'),dt('2026-12-26')]);
 }
 const runs=['A','F','R','X','Q','U','L','Y','H','G','T','M']"""),
 ('  if(!direct(s,i))continue;',quality+'  if(!direct(s,i))continue;'),
 (" if(v==='A')return orig;", """ if(['Q','U'].includes(v))return map(s=>{
   const i=orig[s];return i.type.B==='retest'&&i.origin==='fast'&&!i['pass'+v]?{...i,code:{}}:i;
 });
 if(!['F','R'].includes(v))return orig;"""),
 ('function build(n,ctx,lo,hi){',extra+'function build(n,ctx,lo,hi){'),
 (' d.variant=v;d.peerChange=peerChange;', ' Object.assign(d,{variant:v,peerChange,cool:{},deferred:{},decisions:[],closedPrice:closed,testWeak,blocks:{},delayLog:[]});'),
 (' r.earlyDelta=r.early-z.net;',audit+' r.earlyDelta=r.early-z.net;'),
 ("e.finish(d,hi,label==='month'?", "e.finish(d,hi,meta.g==='last'?'10 天到期':label==='month'?"),
 (' data.trades.push(...local);',' data.trades.push(...local);'+events),
 ('if(!maybe&&!Object.keys(d.positions).length','if(!maybe&&!Object.keys(d.deferred).length&&!Object.keys(d.positions).length'),
 (p[p.index('const old=read('):],finish)])
