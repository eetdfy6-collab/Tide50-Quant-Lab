import {signals,regimes} from '../wave.mjs';
import assert from 'node:assert/strict';
import {pairs,M,H,Q,x,lots,tiers,cn,funds} from './inputs.mjs';
import {offersAt} from './offers.mjs';
import {sig,second,rangeTimes,decision} from '../regime.mjs';
export function simulate(id,lo,hi,lev,feeBp=5,slipBp=6,delay=1,config={}){
 assert(['B','S','AS','AP','P','C','CP','L','LP','U','E','H','R2','V2','LR','LV','JX','KX','JR','B4','Z','LZ'].includes(id)&&lev===100);
 const wave=!!config.wave,overlay=['R2','V2','LR','LV','JR'].includes(id),quiet=['V2','LV'].includes(id);
 const longWait=['JX','KX','JR'].includes(id);
 const passive=!!config.passive,placed=new Map();
 let outOfTape=0,makerOrders=0,skipped=0;
 const traderFee=(config.maker??2)/10000;
 const filled=new Set();const step=Q,small=['X','Y'].includes(id);
 const filters=new Map(),setups=new Set();
 const mark=(i,s,reason)=>{filters.set(s+'/'+i.bar,reason)};
 const guard=true, invalidate=!!config.S;
 const completePair=(s,t,d)=>pairs.every(sym=>sig.get(t)[sym].er>=.30&&sig.get(t)[sym].dir24===d);

 const fee=feeBp/10000,sl=slipBp/10000,cap=2;
 const {ladder=false,risk=0}=config;assert(risk===0);
 const base=true;let guards=new Set(), invalidated=0;
 let cash=100,peak=100,low=100,dd=0,breach=null,firstDenied=null,held=0,both=0,parallel=0,maxGross=0;
 let minHead=100,loses=0,streak=0,skipSize=0,skipCap=0,due=0,collisions=0;
 const queue=new Map(),pos=new Map(),trades=[],used={},seen={},dayEq={},denied=new Set(),blocked=new Set();
 const lag=config.lag?M:0;
 const prior=!!config.prior,stopSl=sl*(config.extra?2:1);
 assert(!lag||prior);
 const vetoes=[];
 const calc=(p,raw,exsl=sl)=>{
  const out=raw*(1-p.d*exsl),f=Math.abs(p.q)*out*fee,rawPnl=p.q*(raw-p.raw);
  const gross=p.q*(out-p.entry),net=gross-p.fee-f+p.fund;
  return {net,rawPnl,gross,exit:out,f,slippage:rawPnl-gross};
 };
 const balance=(t,which,wick=false)=>{
  let eq=cash,req=0,notional=0;
  for(const p of pos.values()){
   const a=x[p.s].m.get(t);
   const px=!wick&&p.passive&&p.time===t&&which===1?p.entry:wick?(p.d>0?Math.max(p.stop,a[3]):Math.min(p.stop,a[2])):a[which];
   const n=Math.abs(p.q)*px;
   eq+=p.q*(px-p.entry);notional+=n;req+=n*(+tiers[p.s].mmr+fee);
  }
  return [eq,req,notional];
 };
 function test(t,stage,key=1,wick=false){
  const [eq,req,n]=balance(t,key,wick);
  if(!wick){peak=Math.max(peak,eq);low=Math.min(low,eq);dd=Math.max(dd,1-eq/peak);maxGross=Math.max(maxGross,n)}
  if(pos.size)minHead=Math.min(minHead,eq-req);
  if(eq<=req){breach={at:cn(t),stage,eq,req,positions:[...pos.keys()]};return false}
  return true;
 }
 function close(p,raw,t,why){
  const r=calc(p,raw,['SL','MOVE'].includes(why)?stopSl:sl);
  if(p.shiftTime)assert(p.shiftTime>p.time&&p.shiftTime<=t);
  assert.equal(pos.get(p.s),p);pos.delete(p.s);
  cash+=r.gross-r.f;
  if(why==='TP'||why==='LOCK')assert(r.net>=p.goal);
  loses=r.net<0?loses+1:0;streak=Math.max(streak,loses);
  trades.push({observed:p.observed,markCheck:p.markCheck,tickCheck:p.tickCheck,shiftTime:p.shiftTime,shiftStop:p.protected?p.stop:null,oldStop:p.oldStop,fundAt:p.fundAt,shiftFloor:p.shiftFloor,
   reserved:p.reserved,tag:p.tag,s:p.s,d:p.d,kind:p.kind,setup:p.setup,signal:p.signal,in:p.time,out:t,rawIn:p.raw,rawOut:raw,
   hitAt:p.hitAt,armed:p.armed,armNet:p.armNet,lockPeak:p.lockPeak,trailRaised:p.trailRaised,originStop:p.initial,backs:p.backs,state:p.state,passive:p.passive,quote:p.quote,entryFee:p.fee,second:p.second,quiet:p.quiet,volratio:p.volratio,firstBounce:p.firstBounce,expected:p.expected,box:p.box,origin:p.origin,ref:p.ref,m0:p.m0,target:p.lock||0,entry:p.entry,exit:r.exit,q:p.q,notional:p.N,margin:p.N/lev,before:p.before,edge:p.edge,stop:p.initial,take:p.take,goal:p.goal,fee:p.fee+r.f,
   slip:r.slippage,funding:p.fund,gross:r.rawPnl,net:r.net,why,er:p.er,rate:p.rate,rv:p.rv,other:p.other,deep:p.deep,best:p.best});
 }
 function fund(t){
  if(!pos.size||!funds.has(t))return;
  for(const {s,rate,price} of funds.get(t)){
   const p=pos.get(s);if(!p||p.time>=t)continue;
   const f=-p.q*price*rate;p.fund+=f;cash+=f;
  }
 }
 let ind,bar,want,prev=100,hasRange=false;
 const selected=config.pick||signals;
 for(let t=lo;t<hi;t+=M){
  if(config.only&&!pos.size&&t>=config.only.bar+5*M)break;
  if(t%step===0){
   bar=t;ind=sig.get(t);
   // Skip idle quarters only if no signal could be due. Entry below always uses fully closed bars.
   hasRange=wave&&selected.has(t)||overlay&&rangeTimes.has(t);
   want=pairs.filter(s=>{
    if(config.solo||config.switch&&regimes.get(t)[s])return false;
    const a=ind[s];if(!a.code[id]||a.start[id]<lo)return false;
    if(config.trendOK&&!config.trendOK(s,t,a.code[id]))return false;
    if(a.code[id]<0){
     const b=ind.BTCUSDT;
     if(s==='BTCUSDT'&&(config.withoutShort||config.BX&&!(b.dir24<0&&ind.ETHUSDT.dir24<0)))return false;
     if(s==='ETHUSDT'&&(config.EX||config.E&&!(b.er>=.30&&b.dir24<0)))return false;
    }
    return true;
   });
   due+=want.length;for(const s of want)if(ind[s].type[id]==='range')setups.add(s+'/'+bar);
   if(t>lo&&(t+8*H)%(24*H)===0){const v=balance(t-M,4)[0];dayEq[cn(t-M).slice(0,10)]=v-prev;prev=v}
  }
  const obs=t-lag,allow=obs-bar>=delay*M&&obs-bar<(longWait?Q:5*M);
  if(!hasRange&&!pos.size&&!want.length&&!queue.size){t=bar+step-M;continue}
  if(!hasRange&&!pos.size&&!allow&&!queue.size){if(obs-bar>=5*M)t=bar+step-M;continue}
  fund(t);
  if(pos.size){
   if(!test(t,'open'))break;
   for(const p of pos.values()){
    const m=x[p.s].m.get(t)[1],raw=x[p.s].tick.get(t)[1],i=ind[p.s],d=p.d;
    if(config.V&&d*(m/p.entry-1)>=p.dist)p.vReady=true;
    if(!p.range&&base&&!p.protected){
     const trigger=d>0?m:(i.qbar??bar)>p.time?(i.qclose??i.close):null;
     if(trigger!=null&&d*(trigger/p.entry-1)>=p.dist){
      p.stop=(d>0?Math.ceil:Math.floor)(p.entry*(1+d*(id==='E'?.0047:.0025))/p.tick)*p.tick;
      p.shiftTime=t;p.oldStop=p.stop;p.fundAt=p.fund;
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
      p.protected=true;
     }
    }
    if(config.V&&p.vReady&&t===bar&&bar-2*Q>p.time){
     let support=d>0?Infinity:-Infinity;
     for(let j=1;j<=30;j++){
      const b=x[p.s].m.get(t-j*M);support=d>0?Math.min(support,b[3]):Math.max(support,b[2]);
     }
     const next=(d>0?Math.floor:Math.ceil)((support-d*.25*p.atr)/p.tick)*p.tick;
     if(d*(next-p.stop)>0){p.stop=next;p.protected=true;p.trailRaised=t}
    }
    const n=calc(p,raw).net;p.best=Math.max(p.best,n);p.deep=Math.min(p.deep,n);
    // Only newly closed quarter-hours whose entire duration follows the fill.
    if(invalidate&&['fast','breakout','retest'].includes(p.kind)&&t===bar&&bar-Q>=p.time){
     p.backs=d*(i.close-p.edge)<0?p.backs+1:0;
    }
    // Never backfill a missed threshold. Any overshoot below the goal is labelled separately.
    const target=d*(m-p.take)>=0&&n>=p.goal;
    const follow=config.R||config.RP&&completePair(p.s,bar,d);
    if(d*(m-p.stop)<=0){close(p,raw,t,p.protected?'MOVE':'SL');continue}
    if(!p.armed&&target&&follow){p.armed=t;p.armNet=n;p.lockPeak=n}
    if(p.armed){
     p.lockPeak=Math.max(p.lockPeak,n);
     p.lock=Math.max(p.goal,.75*p.lockPeak);
    }
    if(p.armed&&t>p.armed&&n<=p.lock)close(p,raw,t,n>=p.goal?'LOCK':'UNDER');
    else if(!p.armed&&target)close(p,raw,t,'TP');
    else if(invalidate&&p.backs>=2&&t===bar&&d*(m-p.edge)<0&&n<=0){close(p,raw,t,'FAIL');invalidated++}
    else if(p.range&&bar===t&&bar>p.time&&d*(i.close-p.edge)<0)close(p,raw,t,'OUT');
    else if(!p.range&&base&&(i.qbar??bar)>p.time&&d*i.trend<0)close(p,raw,t,'TURN');
    else if(t-p.time>=12*H)close(p,raw,t,'TIME');
   }
   if(!test(t,'after-exit'))break;
  }
  const known=lag&&t===bar&&t>lo?sig.get(bar-Q):ind;
  const offers=offersAt({t:obs,queue,marks:x,indicators:known,held:pos,used,candidates:allow?want:[],delay,mode:id,rejectBounce:config.B});
  if(hasRange){
   const rt=Math.floor(t/(5*M))*5*M;
   if(t>=rt+delay*M&&t<rt+5*M){
    for(const c of selected.get(bar)||[]){
     if(config.only&&c!==config.only)continue;
     if(c.bar!==rt||rt<lo||config.sweep&&!c.box.crossed||config.volume&&c.ratio<1||config.flat&&!c.flat)continue;
     const key=c.s+'/'+rt;
     setups.add(key);
     if(offers.has(c.s)||pos.has(c.s)||queue.has(c.s)||used[c.s]===rt)continue;
     if(rt===bar&&want.includes(c.s))continue;
     offers.set(c.s,c);
    }
   }
  }
  const submitted=[];
  function commit(p){
   const {s,d}=p;
   if(pos.size&&[...pos.values()].some(v=>v.d===d))collisions++;
   if(id==='H')filled.add(s+'/'+p.origin);
   pos.set(s,p);cash-=p.fee;used[s]=p.signal;
  }
  for(const s of pairs){
   if(!offers.has(s)||pos.has(s))continue;
   if(pos.size>=cap){blocked.add(s+bar);continue}
   const source=offers.get(s),ext=source.extras?.[id],i=ext?{...source,atr:ext.atr,box:ext.box}:source;
   const d=i.code[id],r=lots[s],px=prior?x[s].m.get(obs-M)[4]:x[s].m.get(t)[1],raw=x[s].tick.get(t)[1];
   const check=prior?x[s].tick.get(obs-M)[4]:raw;
   assert(obs>=i.bar+M&&obs<=t&&i.start[id]>=lo);
   const ordinary=!['range','wait'].includes(i.type[id]),kind=i.type[id],edge=i.edges[id];
   if(config.withoutShort&&s==='BTCUSDT'&&d<0||config.noEth&&s==='ETHUSDT'&&d<0||config.noFast&&kind==='fast')continue;
   const state=decision(source.wave?sig.get(bar)[s]:i,d,kind,config.model);
   if(state.reject)continue;
   if((ordinary||kind==='range')&&config.turn){
    const b=x[s].m.get(obs-M);
    if(d*(b[4]-b[1])<=0){if(kind==='range'&&!filters.has(s+'/'+i.bar))mark(i,s,'turn');continue}
   }
   const reserved=+([...pos.values()].some(z=>z.d===d)||submitted.some(([z])=>z.d===d));
   if(config.block&&reserved){blocked.add(s+bar);continue}
   const rest=ordinary&&(state.rest||config.makerAll)||kind==='range'&&config.makerW;
   const round=d>0?Math.floor:Math.ceil;
   const quote=rest?round((ordinary?i.close*(1-d*.0022):i.box.limit)/r.tick)*r.tick:0;
   if(rest&&(d*(check-quote)<r.tick-1e-7||d*(raw-quote)<r.tick-1e-7)){skipped++;continue}
   if(rest&&(Math.abs(quote/i.close-1)>.005||(['breakout','fast','range'].includes(kind)&&d*(quote-edge)<=0)))continue;
   if(rest&&kind==='range'&&d*(quote-i.box.mid)>=0)continue;
   if(id==='H'&&filled.has(s+'/'+ext.origin))continue;
   if(id==='U'&&[...pos.values()].some(v=>v.d===d)){blocked.add(s+bar);continue}
   if(!rest&&(['L','LP','LR','LV','B4','LZ'].includes(id)||longWait||id==='H'&&ext.method==='L')&&!['wait','range'].includes(i.type[id])&&d*(px/i.close-1)>-.0022)continue;
   if(guard&&(kind==='breakout'||kind==='fast')&&(d*(px-edge)<=0||d*(px-i.close)>.5*i.atr)){
    guards.add(s+i.bar);continue;
   }
   if(kind==='continue'&&(d*(px-edge)<=0||d*(px-i.originPrice)>.50*i.anchorATR)){guards.add(s+i.bar);continue}
   const range=kind==='range';
   if(range){
    mark(i,s,'price');
    if(d*(px-edge)<=0||d*(px-i.box.mid)>=0)continue;
   }
   if(Math.abs(px/i.close-1)>.005)continue;
   if(config.edge&&ordinary&&(d*(px-edge)<=0||d*(check-edge)<=0||rest&&d*(quote-edge)<=0)){
    vetoes.push({s,d,signal:i.bar,t,px,check,edge,quote,kind});continue;
   }
   const entry=rest?quote:raw*(1+d*sl),[eq,,gross]=balance(t,1),openFee=rest?traderFee:fee;
   if(config.expire&&rest){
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
   if(range&&ext?.vwap&&(d*(raw-edge)<=0||d*(raw-i.box.mid)>=0||d*(entry-edge)<=0||d*(entry-i.box.mid)>=0)){
    mark(i,s,'price');continue;
   }
   if(config.tight&&ordinary&&d*(entry*(1+d*openFee)/i.close-1)>-.0022)continue;
   if(id==='KX'&&!['wait','range'].includes(kind)&&d*(entry*(1+d*fee)/i.close-1)>-.0022)continue;
   let dist=Math.min(.02,Math.max(.008,2*i.atr/(range?i.close:sig.get(i.bar)[s].close)));
   let budget=(config.half&&reserved?.025:.05)*eq*lev;
   if(risk>0){
    const occupied=[...pos.values()].filter(z=>z.d===d).reduce((n,z)=>n+z.N*(z.dist+.0022),0);
    const freeRisk=Math.max(0,Math.min(eq*risk,eq*risk*1.5-occupied));
    budget=Math.min(budget,freeRisk/(dist+.0022));
   }
   const q=d*Math.floor(budget/(entry*r.step)+1e-10)*r.step,N=Math.abs(q)*entry;
   if(Math.abs(q)<r.min-1e-12||Math.abs(q)>r.max||eq-gross/lev<N/lev+N*openFee+Math.max(0,q*(entry-px))){
    denied.add(s+bar);firstDenied??=cn(t);continue;
   }
   let stop=(d>0?Math.ceil:Math.floor)(entry*(1-d*dist)/r.tick)*r.tick;
   let take=(d>0?Math.floor:Math.ceil)(entry*(1+2*d*dist)/r.tick)*r.tick;
   const goal=range&&small?0:Math.max(4,.8*N/lev);
   let expected=0;
   if(range){
    stop=(d>0?Math.floor:Math.ceil)(((ext?.vwap?i.box.extreme:edge)-d*.25*i.atr)/r.tick)*r.tick;
    take=(d>0?Math.ceil:Math.floor)((d>0?i.box.high:i.box.low)/r.tick)*r.tick;
    dist=d*(entry-stop)/entry;
    if(dist<=0||dist>.02){mark(i,s,'stop');continue}
    if(d*(take-entry)+1e-10<2*dist*entry){mark(i,s,'room');continue}
    const exit=take*(1-d*sl);
    expected=rest?q*(exit-entry)-N*openFee-Math.abs(q)*exit*fee:q*(exit-entry)-(N+Math.abs(q)*exit)*fee;
    if(expected<=0){mark(i,s,'friction');continue}
    if(expected<goal){mark(i,s,'goal');continue}
    if(!rest)mark(i,s,'opened');
   }
   assert(N<=budget+1e-6&&N>0&&d*(entry-stop)>0&&d*(take-entry)>0);
   const p={observed:obs,markCheck:px,tickCheck:check,reserved,tag:regimes.get(bar)[s]?1:0,s,d,q,N,state,atr:i.atr,hitAt:i.hitAt,backs:0,edge,before:eq,time:t,entry,raw:rest?entry:raw,quote:raw,passive:rest,stop,initial:stop,take,dist,second:!!i.retest,quiet:i.quiet,volratio:i.ratio,firstBounce:i.firstBounce,origin:ext?.origin??i.bar,ref:ext?.reference??i.close,m0:x[s].m.get(t)[1],fee:N*openFee,fund:0,goal,range,expected,box:range?i.box:null,
    tick:r.tick,setup:i.start[id],signal:i.bar,kind:i.type[id],er:i.er,rate:i.rate,rv:i.v,other:pos.size,deep:0,best:0};
   if(rest&&range)mark(i,s,'queue');
   if(rest)submitted.push([p,i,r]);else commit(p);
  }
  // Every simultaneous proposal was sized before looking at either candle's extrema.
  for(const [p,i,r] of submitted){
   const {s,d,entry}=p, print=x[s].tick.get(t),key=s+'/'+p.signal;
   let attempt=placed.get(key);
   if(!attempt){
    attempt={s,d,kind:p.kind,signal:p.signal,first:t,limit:entry,tries:0,fill:null,maxPen:-Infinity};
    placed.set(key,attempt);
   }
   assert(attempt.fill===null&&attempt.limit===entry&&t>=p.signal+delay*M);
   makerOrders++;attempt.tries++;attempt.last=t;
   const through=d*(entry-print[d>0?3:2]);
   attempt.maxPen=Math.max(attempt.maxPen,through/entry*10000);
   const hurdle=config.rule==='touch'?0:config.rule==='strict'?Math.max(r.tick,.0005*entry):r.tick;
   if(print[5]<=0||through+1e-8<hurdle)continue;
   attempt.fill=t;p.other=pos.size;
   if(p.range)mark(i,s,'opened');
   commit(p);
  }
  if(pos.size){
   if(!test(t,'post-fill')||!test(t,'simultaneous-stress',1,true))break;
   held++;if(pos.size===2){both++;if(pos.get(pairs[0]).d===pos.get(pairs[1]).d)parallel++}
   for(const p of pos.values()){
    const a=x[p.s].m.get(t),z=x[p.s].tick.get(t),d=p.d;
    if(d*(a[d>0?3:2]-p.stop)<=0){
     const approx=p.stop*z[1]/a[1];
     if(approx<z[3]-1e-8||approx>z[2]+1e-8)outOfTape++;
     close(p,config.clip?Math.max(z[3],Math.min(z[2],approx)):approx,t+M-1,p.protected?'MOVE':'SL');
    }
   }
   if(!test(t,'close',4))break;
  }
 }
 if(!breach){
  fund(hi);
  if(test(hi-M,'boundary',4)){
   for(const p of pos.values())close(p,x[p.s].tick.get(hi-M)[4],hi,'END');
   test(hi-M,'end',4);
  }
 }
 const sum=key=>trades.reduce((v,z)=>v+z[key],0);
 const net=sum('net'),fees=sum('fee'),funding=sum('funding'),slip=sum('slip');
 assert(Math.abs(sum('gross')-fees-slip+funding-net)<1e-6);
 if(!breach){
  assert(Math.abs(cash-100-net)<1e-6);
  dayEq[cn(hi-M).slice(0,10)]=cash-prev;
  assert(Math.abs(Object.values(dayEq).reduce((a,b)=>a+b,0)-net)<1e-6);
 }
 const n=trades.length,w=trades.filter(p=>p.net>0).length,targets=trades.filter(p=>p.why==='TP'||p.why==='LOCK');
 const posGain=trades.reduce((a,p)=>a+Math.max(p.net,0),0),neg=net-posGain;
 const stat={id,lev,feeBp,slipBp,delay,guards:guards.size,invalidated,lo:cn(lo),hi:cn(hi),breach,firstDenied,n,w,wr:n?w/n*100:null,raw:sum('gross'),fees,funding,slip,
  net:breach?null:net,avg:!breach&&n?net/n:null,reb65:breach?null:net+fees*.65,dd:dd*100,low,minHead,maxGross,streak,due,collisions,
  bestDayRemoved:breach?null:net-Math.max(0,...Object.values(dayEq)),blocked:blocked.size,denied:denied.size,held:100*held*M/(hi-lo),both,parallel,
  tps:targets.length,minTake:targets.length?Math.min(...targets.map(t=>t.net)):null,pf:neg<0?posGain/-neg:null};
 const counts={};
 for(const key of setups){const reason=filters.get(key)||'busy';counts[reason]=(counts[reason]||0)+1}
 assert((counts.opened||0)===trades.filter(z=>z.kind==='range').length||breach);
 return {stat,trades,dayEq,counts,placed,outOfTape,makerOrders,skipped,vetoes};
}
