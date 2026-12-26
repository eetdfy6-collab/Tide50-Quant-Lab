from common import *
for f in sorted(Path('archive/src').glob('*.mjs'))+[Path('archive/regime.mjs'),Path('archive/events.mjs')]:
 n=f.stem;s=f.read_text('utf8').replace("'../prior/","'../archive/prior/")
 def r(old,new):
  global s
  s=edit(s,old,new)
 if n=='inputs':
  r(",'..','prior','base'",",'..','archive','prior','base'")
  r("group=process.argv[2],full=group==='full',join=group==='joined'||full,hold=group==='hold',oos=group==='oos';","group=process.argv[2],full=group==='dev'||group==='all',join=full,hold=false,oos=group==='new';")
  r("['continuous','fresh','isolated','joined','hold','full','oos']", "['all','dev','new']")
  r("begin=Date.parse(full||oos?", "begin=Date.parse(group!=='dev'?'2025-01-01T00:00:00+08:00':full||oos?")
  r("until=oos?Date.parse('2025-05-01", "until=oos?Date.parse('2025-03-01")
  r("oos?'../../../../../march'", "oos?'../../../../../../jan'")
  r("if(full)chunks.unshift([begin,Date.parse('2025-05-01T00:00:00+08:00'),'../../../../../march']);","""const march1=Date.parse('2025-03-01T00:00:00+08:00');
if(full)chunks.unshift([march1,Date.parse('2025-05-01T00:00:00+08:00'),'../../../../../march']);
if(group==='all')chunks.unshift([begin,march1,'../../../../../../jan']);""")
 if n=='offers':
  r('candidates,delay,mode})','candidates,delay,mode,rejectBounce})')
  r('  if(last[2]>=level){',"""  if(rejectBounce){
   if(orig.hitAt===undefined){if(last[2]>=level)orig.hitAt=t;continue}
   if(t<=orig.hitAt||last[4]>=last[1]||last[4]>=level)continue;
  }
  if(rejectBounce||last[2]>=level){""")
  r("queue.set(s,a);","queue.set(s,{...a});")
 if n=='engine':
  r('const guard=true, invalidate=false;',"""const guard=true, invalidate=!!config.S;
 const completePair=(s,t,d)=>pairs.every(sym=>sig.get(t)[sym].er>=.30&&sig.get(t)[sym].dir24===d);""")
  r("   state:p.state,passive:", "   hitAt:p.hitAt,armed:p.armed,armNet:p.armNet,lockPeak:p.lockPeak,trailRaised:p.trailRaised,originStop:p.initial,backs:p.backs,state:p.state,passive:")
  r("   want=pairs.filter(s=>ind[s].code[id]&&ind[s].start[id]>=lo&&!(config.withoutShort&&s==='BTCUSDT'&&ind[s].code[id]<0));", """   want=pairs.filter(s=>{
    const a=ind[s];if(!a.code[id]||a.start[id]<lo)return false;
    if(a.code[id]<0){
     const b=ind.BTCUSDT;
     if(s==='BTCUSDT'&&(config.withoutShort||config.BX&&!(b.dir24<0&&ind.ETHUSDT.dir24<0)))return false;
     if(s==='ETHUSDT'&&(config.EX||config.E&&!(b.er>=.30&&b.dir24<0)))return false;
    }
    return true;
   });""")
  r("delay,mode:id});","delay,mode:id,rejectBounce:config.B});")
  r("const p={s,d,q,N,state,backs:0,", "const p={s,d,q,N,state,atr:i.atr,hitAt:i.hitAt,backs:0,")
  r("if(invalidate&&p.kind!=='wait'&&p.kind!=='pullback'&&t===bar&&bar-Q>=p.time)", "if(invalidate&&['fast','breakout','retest'].includes(p.kind)&&t===bar&&bar-Q>=p.time)")
  r("if(invalidate&&p.backs>=2&&t===bar&&n<=0)", "if(invalidate&&p.backs>=2&&t===bar&&d*(m-p.edge)<0&&n<=0)")
  r("    if(!p.range&&base&&!p.protected){","""    if(config.V&&d*(m/p.entry-1)>=p.dist)p.vReady=true;
    if(!p.range&&base&&!p.protected){""")
  r('    const n=calc(p,raw).net;',"""    if(config.V&&p.vReady&&t===bar&&bar-2*Q>p.time){
     let support=d>0?Infinity:-Infinity;
     for(let j=1;j<=30;j++){
      const b=x[p.s].m.get(t-j*M);support=d>0?Math.min(support,b[3]):Math.max(support,b[2]);
     }
     const next=(d>0?Math.floor:Math.ceil)((support-d*.25*p.atr)/p.tick)*p.tick;
     if(d*(next-p.stop)>0){p.stop=next;p.protected=true;p.trailRaised=t}
    }
    const n=calc(p,raw).net;""")
  r("""    if(ladder&&n>=1.5*p.goal&&(p.lock||d*(m-p.take)>=0))p.lock=Math.max(p.lock||0,p.goal,.75*n);
    if(d*(m-p.stop)<=0)close(p,raw,t,p.protected?'MOVE':'SL');
    else if(p.lock&&n<=p.lock)close(p,raw,t,n>=p.goal?'LOCK':'UNDER');
    else if(!p.lock&&d*(m-p.take)>=0&&n>=p.goal)close(p,raw,t,'TP');""","""    const target=d*(m-p.take)>=0&&n>=p.goal;
    const follow=config.R||config.RP&&completePair(p.s,bar,d);
    if(d*(m-p.stop)<=0){close(p,raw,t,p.protected?'MOVE':'SL');continue}
    if(!p.armed&&target&&follow){p.armed=t;p.armNet=n;p.lockPeak=n}
    if(p.armed){
     p.lockPeak=Math.max(p.lockPeak,n);
     p.lock=Math.max(p.goal,.75*p.lockPeak);
    }
    if(p.armed&&t>p.armed&&n<=p.lock)close(p,raw,t,n>=p.goal?'LOCK':'UNDER');
    else if(!p.armed&&target)close(p,raw,t,'TP');""")
 change(f.as_posix(),f.relative_to('archive').as_posix(),s)
print('PASS generated sources')
