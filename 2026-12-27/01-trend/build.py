import difflib,hashlib
from pathlib import Path as P
def stage(src, target, digest, changes):
    old=P(src).read_text('utf8')
    assert hashlib.sha256(P(src).read_bytes()).hexdigest()==digest.lower()
    code=old
    for a,b in changes:
        assert code.count(a)==1,(a,code.count(a))
        code=code.replace(a,b)
    out=P(target)
    out.write_bytes(code.encode('utf8'))
    diff=''.join(difflib.unified_diff(old.splitlines(True),code.splitlines(True),src,target))
    P(target+'.patch').write_bytes(diff.encode('utf8'))
    assert out.read_bytes()==code.encode('utf8')
    print(target,hashlib.sha256(out.read_bytes()).hexdigest())
stage('ref/inputs.mjs','lab/src/inputs.mjs','1991A46FA2C276D1E213AF26B3ED8105C9DCC6AB611A61FE862C69C8D7EF7752',[
("const external=process.argv.includes('--hold');","const outside=process.argv.includes('--outside'),external=outside||process.argv.includes('--hold');"),
("begin=external?", "begin=outside?Date.parse('2024-10-01T00:00:00+08:00'):external?"),
("until=external?", "until=outside?Date.parse('2024-12-01T00:00:00+08:00'):external?"),
("path.resolve('reserve')","path.resolve(outside?'outside':'reserve')")])
stage('lab/src/flow-engine.mjs','lab/src/execution.mjs','04028B0201E7990840B89C2D1EF0D5213F42342DA06433381F47E8DBE27B14DB',[
(" const calc=(p,raw)=>{", """ const lag=config.lag?M:0;
 const prior=!!config.prior,stopSl=sl*(config.extra?2:1);
 assert(!lag||prior);
 const vetoes=[];
 const calc=(p,raw,exsl=sl)=>{"""),
("const out=raw*(1-p.d*sl)","const out=raw*(1-p.d*exsl)"),
("const r=calc(p,raw);","""const r=calc(p,raw,['SL','MOVE'].includes(why)?stopSl:sl);
  if(p.shiftTime)assert(p.shiftTime>p.time&&p.shiftTime<=t);"""),
("trades.push({reserved:", """trades.push({observed:p.observed,markCheck:p.markCheck,tickCheck:p.tickCheck,shiftTime:p.shiftTime,shiftStop:p.protected?p.stop:null,oldStop:p.oldStop,fundAt:p.fundAt,shiftFloor:p.shiftFloor,
   reserved:"""),
("      p.protected=true;","""      p.shiftTime=t;p.oldStop=p.stop;p.fundAt=p.fund;
      if(config.net){
       // Reprice protection once, including only known funding. No data after t.
       const expectedFee=config.fixed ? .0005 : fee,expectedSlip=config.fixed ? .0006 : stopSl;
       const inCost=config.fixed?p.N*(p.passive ? .0002 : .0005):p.fee;
       const rawGoal=(p.q*p.entry+inCost-p.fund+.001*p.N)/((p.q-Math.abs(p.q)*expectedFee)*(1-d*expectedSlip));
       const tickGoal=(d>0?Math.ceil:Math.floor)(rawGoal/p.tick)*p.tick;
       if(d*(tickGoal-p.stop)>0)p.stop=tickGoal;
       const execution=p.stop*(1-d*expectedSlip);
       p.shiftFloor=(p.q*(execution-p.entry)-inCost-Math.abs(p.q)*execution*expectedFee+p.fund)/p.N*10000;
       assert(p.shiftFloor>=10-1e-5&&d*(p.stop-p.oldStop)>=0);
      }
      p.protected=true;"""),
("const allow=t-bar>=delay*M&&t-bar<(longWait?Q:5*M);","const obs=t-lag,allow=obs-bar>=delay*M&&obs-bar<(longWait?Q:5*M);"),
("if(t-bar>=5*M)t=bar+step-M;","if(obs-bar>=5*M)t=bar+step-M;"),
("const offers=offersAt({t,queue,marks:x,indicators:ind", """const known=lag&&t===bar&&t>lo?sig.get(bar-Q):ind;
  const offers=offersAt({t:obs,queue,marks:x,indicators:known"""),
("const d=i.code[id],r=lots[s],px=x[s].m.get(t)[1],raw=x[s].tick.get(t)[1];", """const d=i.code[id],r=lots[s],px=prior?x[s].m.get(obs-M)[4]:x[s].m.get(t)[1],raw=x[s].tick.get(t)[1];
   const check=prior?x[s].tick.get(obs-M)[4]:raw;
   assert(obs>=i.bar+M&&obs<=t&&i.start[id]>=lo);"""),
("const b=x[s].m.get(t-M);","const b=x[s].m.get(obs-M);"),
("if(rest&&d*(raw-quote)<r.tick-1e-7)", "if(rest&&(d*(check-quote)<r.tick-1e-7||d*(raw-quote)<r.tick-1e-7))"),
("   const entry=rest?quote:", """   if(config.edge&&ordinary&&(d*(px-edge)<=0||d*(check-edge)<=0||rest&&d*(quote-edge)<=0)){
    vetoes.push({s,d,signal:i.bar,t,px,check,edge,quote,kind});continue;
   }
   const entry=rest?quote:"""),
("const p={reserved,tag:", "const p={observed:obs,markCheck:px,tickCheck:check,reserved,tag:"),
("origin:ext?.origin??i.bar,ref:ext?.reference??i.close,m0:px,", "origin:ext?.origin??i.bar,ref:ext?.reference??i.close,m0:x[s].m.get(t)[1],"),
("   if(range&&ext?.vwap&&", """   if(config.expire&&rest){
    assert(lag===M&&prior);
    const latest=x[s].m.get(t-M);
    if(t-i.bar>=5*M||config.refresh&&d*(latest[4]-latest[1])<=0){
     vetoes.push({s,d,signal:i.bar,t,px,check,edge,quote,kind,why:t-i.bar>=5*M?'expired':'reversed'});
     continue;
    }
   }
   if(config.ioc&&!rest){
    assert(prior&&lag===M);
    const limit=round(check*(1+d*sl)/r.tick)*r.tick;
    if(d*(entry-limit)>1e-8){
     vetoes.push({s,d,signal:i.bar,t,px,check,edge,quote:limit,kind,rejected:entry});continue;
    }
   }
   if(range&&ext?.vwap&&"""),
("return {stat,trades,dayEq,counts,placed,outOfTape,makerOrders,skipped}", "return {stat,trades,dayEq,counts,placed,outOfTape,makerOrders,skipped,vetoes}")
])
