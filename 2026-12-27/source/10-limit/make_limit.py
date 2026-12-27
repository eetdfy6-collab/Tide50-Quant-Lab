from pathlib import Path
import difflib,hashlib
def gen(old,new,edits):
 a=Path(old).read_text('utf8');b=a
 for k,v in edits:
  assert b.count(k)==1,k
  b=b.replace(k,v)
 for name,body in [(new,b),(new+'.patch',''.join(difflib.unified_diff(a.splitlines(True),b.splitlines(True),old,new)))]:
  p=Path(name);raw=body.encode()
  if not p.exists() or __import__("sys").argv[1:]==["--generate"]:p.write_bytes(raw)
  assert p.read_bytes()==raw,p
 print(new,hashlib.sha256(Path(new).read_bytes()).hexdigest()[:16])
gen('lab/src/p0input.mjs','lab/src/limitinput.mjs',[
 ("const may24=process.argv.includes('--may24')","const march24=process.argv.includes('--march24'),april24=march24||process.argv.includes('--april24'),may24=april24||process.argv.includes('--may24')"),
 ("begin=may24?","begin=march24?Date.parse('2024-03-01T00:00:00+08:00'):april24?Date.parse('2024-04-01T00:00:00+08:00'):may24?"),
 ("until=may24?","until=march24?Date.parse('2024-04-01T00:00:00+08:00'):april24?Date.parse('2024-05-01T00:00:00+08:00'):may24?"),
 ("path.resolve(may24?","path.resolve(march24?'march24':april24?'april24':may24?")])
logic="""
// Research only. No exchange methods. Build a frozen order from the known placement equity.
const pendingSet='PSBDTWH';
const snap=(x,tick,dir)=>Number(((dir>0?Math.floor(x/tick+1e-8):Math.ceil(x/tick-1e-8))*tick).toPrecision(13));
function submit(d,s,t,i,r,trigger){
 const v=d.variant,dir=i.code.B,market=d.quotes[s].trade;
 if(v==='Y')return enter(d,s,t,i,r);
 if(v==='Z')return enter(d,s,t,{...i,passPrice:market},r);
 ok(pendingSet.includes(v)&&!d.orders[s]&&!d.positions[s]&&i.origin==='fast');
 const tick=r.tick,limit=snap(v==='B'?(market+i.extreme)/2:v==='D'?trigger:i.extreme,tick,dir);
 const log={s,signal:i.bar,post:t,expiry:t+M*(v==='S'?5:15),dir,market,tick,limit,extreme:i.extreme,trigger,edge:i.edges.B,status:'pending',firstTouch:null};
 d.orderLog.push(log);
 if(dir*(market-limit)<=tick*1e-6){log.status='marketable';log.endAt=t;return 'cross'}
 // A synthetic ticket is priced now but cannot change the live paper state before a completed bar.
 const draft={...d,ledger:[],events:[],positions:{...d.positions},used:{...d.used}};
 const msg=enter(draft,s,t,{...i,passPrice:limit,portion:v==='H'?.5:1},r);
 if(msg!=='管理持仓'){log.status='reject';log.endAt=t;log.reject=msg;return 'reject'}
 const o=draft.ledger[0],p=draft.positions[s];
 Object.assign(log,{q:o.q,eqPost:o.eqBefore,stop:o.stop,take:o.take,margin:o.margin});
 d.orders[s]={log,o,p};
 return 'posted';
}
function endOrder(d,s,t,status){
 const a=d.orders[s];ok(a&&a.log.status==='pending');
 a.log.status=status;a.log.endAt=t;delete d.orders[s];
}
// Examine only the minute that has already closed. Recognize a fill before any cancel based on that close.
export function matchOrders(d,t,quotes,candles,inds,final=false){
 if(!Object.keys(d.orders).length)return 0;
 let extra=0;
 const equity=d.eq;
 for(const [s,{log,o,p}] of Object.entries(d.orders)){
  const u=t-M,dir=log.dir;
  ok(!d.positions[s]&&u>=log.post&&u<log.expiry&&d.last===u);
  const a=d.deals(s,u),mark=candles[s];
  ok(a[0]===u&&mark[0]===u&&a[5]>=0);
  const crossed=dir*(log.limit-a[dir>0?3:2])/log.tick,skip=d.variant==='W'&&u===log.post;
  if(!skip&&a[5]>0&&crossed>=-1e-6&&!log.firstTouch)log.firstTouch=u;
  if(!skip&&a[5]>0&&crossed>=(d.variant==='T'?0:1)-1e-6){
   // p.since is the minute label, not an assumed executable open price.
   const n=++d.entries;
   Object.assign(o,{t:u,n});Object.assign(p,{since:u,n});
   const overlap=dir*(mark[dir>0?3:2]-p.stop)<=0;
   Object.assign(log,{fillMinute:u,eqMinute:equity,extremePrint:a[dir>0?3:2],vol:a[5],overlap,
    entryGap:dir*(a[1]-log.limit)<=0,closeThrough:dir*(mark[4]-log.edge)<=0,
    ticks:crossed,qtyContracts:Math.abs(p.q)/d.unit(s)});
   ok(dir*(p.entry-log.limit)===0&&o.margin<=.05*log.eqPost+1e-7);
   d.positions[s]=p;d.ledger.push(o);d.used[s]=o.signal;
   d.cash-=o.fee;d.fees+=o.fee;extra++;
   endOrder(d,s,t,'fill');continue;
  }
  if(t>=log.expiry){endOrder(d,s,t,'expired');continue}
  if(final){endOrder(d,s,t,'end');continue}
  if(dir*(mark[4]-log.edge)<=0){endOrder(d,s,t,'invalid');continue}
  const i=inds[s];
  if(i.trend*dir<0){endOrder(d,s,t,'opposite');continue}
  if(i.bar>log.post&&i.code.B){endOrder(d,s,t,'new');continue}
  if(skip&&dir*(quotes[s].trade-log.limit)<=log.tick*1e-6){endOrder(d,s,t,'lateCross');continue}
 }
 return extra;
}
"""
for folder in ['reference','A2']:
 raw=Path(folder+'/p0engine.mjs').read_text('utf8')
 gen(folder+'/p0engine.mjs',folder+'/limitengine.mjs',[
  (raw[raw.index(" if((d.variant==='H'"):raw.index(" delete d.positions[s];note")],""),
  (raw[raw.index(' const stamp=d.cool'):raw.index(" if((kind==='breakout'")],""),
  (raw[raw.index("  else if(p.kind==='fast'&&['X'"):raw.index('\n }\n mark(d,t);',raw.index("  else if(p.kind==='fast'&&['X'"))],""),
  ("(dir>0||(p.kind==='fast'&&d.variant==='J'))","(dir>0)"),
  ("const entry=quote.trade*(1+dir*SL);","const entry=i.passPrice??(quote.trade*(1+dir*SL));"),
  ("const q=dir*Math.floor(budget/(entry*r.step)+1e-10)*r.step", "const q=dir*Math.floor(Math.floor(budget/(entry*r.step)+1e-10)*(i.portion??1))*r.step"),
  ("&&Math.abs(px/entry-1)<.01","&&(i.passPrice!=null||Math.abs(px/entry-1)<.01)"),
  ('export function finish(d,t,',logic+'\nexport function finish(d,t,'),
  ("held=new Map(Object.entries(d.positions));","held=new Map(Object.entries({...d.positions,...d.orders}));"),
  ("event.reason=enter(d,s,t,{...a,close:last,reference:last},rules[s]);","event.reason=d.variant==='L'?enter(d,s,t,{...a,close:last,reference:last},rules[s]):submit(d,s,t,{...a,close:last,reference:last},rules[s],a.close);"),
  ("['L','Y'].includes(d.variant)","('LYZ'+pendingSet).includes(d.variant)")])
endcheck="""
assert(!data.choices.length&&!data.blocks.length);
if(!['april24','march24'].includes(label)){
 const old=read('ref/'+label+'.json');
 for(const n of ['A','F','Y','A2','F2','Y2']){
  const test=r=>r.n===n;
  assert.deepEqual(data.accounts.filter(test),old.accounts.filter(test));
  assert.deepEqual(data.trades.filter(test),old.trades.filter(test));
  assert.deepEqual(data.delayed.filter(test),old.delayed.filter(test));
  data.matched+=old.accounts.filter(test).length;data.matchedTrades+=old.trades.filter(test).length;
 }
}
const output={accounts:data.accounts,trades:data.trades,orders:data.orders,matched:data.matched,matchedTrades:data.matchedTrades};
const raw=JSON.stringify(output),path='runs/'+label+'.json';
if(!fs.existsSync(path)&&process.argv.includes('--save'))fs.writeFileSync(path,raw,{flag:'wx'});
assert(fs.readFileSync(path,'utf8')===raw);
console.log('PASS',label,intervals.length,'periods',data.accounts.length,'accounts',data.trades.length,'trades',data.orders.length,'orders',data.matched,'baselines',data.matchedTrades,'matched trades');
"""
count="""
function resolve(st,t,quotes,candles,inds,final=false){
 const {d,e}=st,before=Object.keys(d.positions).length;
 const hits=e.matchOrders(d,t,quotes,candles,inds,final);
 if(hits){
  assert(before+hits<=2);
  if(!before)st.minutes++;
  if(before+hits===2)st.both++;
 }
}
"""
outlog="""
 for(const a of d.orderLog){
  assert(a.status!=='pending'&&a.endAt>=a.post&&a.endAt<=a.expiry);
  const z=local.find(z=>z.s===a.s&&z.signal===cn(a.signal)&&z.type==='retest');
  assert(!!z===(a.status==='fill'));
  if(z){
   assert(z.entry===cn(a.fillMinute)&&z.entryPrice===a.limit&&z.q===a.q&&z.exit>=cn(a.endAt));
   near(z.margin,a.margin);
   if(a.overlap&&a.endAt<hi)assert(z.why==='止损'&&z.exit===cn(a.endAt));
  }
  const row={...meta,...a};
  for(const j of ['post','signal','endAt','firstTouch','expiry','fillMinute'])if(row[j])row[j]=cn(row[j]);
  data.orders.push(row);
 }
"""
p=Path('p0.mjs').read_text('utf8')
gen('p0.mjs','limit.mjs',[
 ('./lab/src/p0input.mjs','./lab/src/limitinput.mjs'),('./reference/p0engine.mjs','./reference/limitengine.mjs'),('./A2/p0engine.mjs','./A2/limitengine.mjs'),
 ("const label=['may24'","const label=['march24','april24','may24'"),
 ("const data={quality:","const data={orders:[],quality:"),
 ("['A','F','R','X','Q','U','L','Y','H','G','T','M']","['A','F','Y','Z','P','S','B','D','T','W','H']"),
 ("assert(fact&&(v!=='B'||fact.room)&&(v!=='K'||fact.clear!==false));","assert(fact);"),
 (" Object.assign(d,{variant:v,", " Object.assign(d,{orders:{},orderLog:[],unit:s=>rules[s].unit,deals:(s,t)=>x[s].tick.get(t),variant:v,"),
 ("function record(st,hi,table,registry){",count+"\nfunction record(st,hi,table,registry){"),
 (" d.quotes=map(s=>({price:x[s].m.get(hi-M)[4]"," resolve(st,hi,null,map(s=>x[s].m.get(hi-M)),null,true);assert(!Object.keys(d.orders).length);\n d.quotes=map(s=>({price:x[s].m.get(hi-M)[4]"),
 ("  const entryRaw=x[o.s].tick.get(o.t)[1],exitRaw=", "  const posted=d.orderLog.find(a=>a.s===o.s&&a.fillMinute===o.t&&a.signal===o.signal);\n  const entryRaw=posted?posted.limit:x[o.s].tick.get(o.t)[1],exitRaw="),
 (" data.trades.push(...local);"," data.trades.push(...local);"+outlog),
 ("if(!maybe&&!Object.keys(d.deferred).length","if(!maybe&&!Object.keys(d.orders).length&&!Object.keys(d.deferred).length"),
 ("   e.tick(d,{t,quotes,candles,inds,rules,rates});", "   if(Object.keys(d.orders).length)resolve(st,t,quotes,candles,inds);\n   e.tick(d,{t,quotes,candles,inds,rules,rates});"),
 (p[p.index("if(label!=='may24'){"):],endcheck)])
