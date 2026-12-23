import assert from 'node:assert/strict';
import fs from 'node:fs';
import {fileURLToPath} from 'node:url';
import {derive,SPAN} from '../transfer/rules.mjs';
const base=fileURLToPath(new URL('.',import.meta.url));
const source=process.argv[2]?process.argv[2]+'/':base+'../../new-chat-2/wave100/';
const read=n=>JSON.parse(fs.readFileSync(source+n,'utf8').replace(/^\uFEFF/,''));
const iso=d=>Date.parse('2026-'+d+'T00:00:00+08:00');
const M=60000,H=60*M,DAY=24*H,FIVE=5*M,from=iso('07-01'),aug=iso('08-01'),sep=iso('09-01'),cut=iso('10-01'),to=iso('12-23')+10*H;
const LEVER=100;
const pairs=['BTCUSDT','ETHUSDT'],map=fn=>Object.fromEntries(pairs.map(s=>[s,fn(s)]));
const ix=s=>s.slice(0,-4);
const aggregate=(rows,t)=>[t,rows[0][1],Math.max(...rows.map(r=>r[2])),Math.min(...rows.map(r=>r[3])),rows.at(-1)[4]];
function collect(m,t,step,n){return Array.from({length:n},(_,i)=>m.get(t+i*step))}
function bars(b,t,step,n){return Array.from({length:n},(_,i)=>{const u=t-step*(n-i);return aggregate(collect(b.five,u,FIVE,3),u)})}
const x=map(s=>{
 const name=ix(s),a=read('inputs/sep-'+name+'.json'),b=read('inputs/main-'+name+'.json'),c=read('marks/'+name+'.json'),z=read('tape/'+name+'.json');
 const ac=read('aug/'+name+'-marks.json'),az=read('aug/'+name+'-tape.json');
 assert(c.m.length===45120&&z.deals.length===45120);
 for(let k=0;k<480;k++){
  assert(c.m.at(k-480).every((t,j)=>Math.abs(t-ac.m[k][j])<1e-8));
  assert(z.deals.at(k-480).every((t,j)=>Math.abs(t-az.deals[k][j])<1e-8));
 }
 c.m=c.m.concat(ac.m.slice(480));z.deals=z.deals.concat(az.deals.slice(480));z.f=z.f.concat(az.f.filter(a=>a[0]>=aug));
 const tape=read('prior/'+name+'.json');
 const m=new Map(),tick=new Map(),v=new Map(),hour=new Map(),five=new Map(),f=z.f.filter(q=>q[0]<sep).concat(a.f.filter(q=>q[0]>=sep),b.f);
 assert(c.warm.length===100&&c.m.length===(sep-from+8*H)/M&&z.deals.length===c.m.length);
 for(let i=0;i<100;i++){const t=from+(i-100)*H;hour.set(t,[t,...c.warm[i]])}
 assert(tape.length===(to-cut)/M);
 let diff=0;
 for(let t=from-8*H;t<to;t+=M){
  const prior=t<sep,j=(t-(prior?from-8*H:t<cut?sep-8*H:cut))/M,q=prior?c:t<cut?a:b;
  const d=prior?[t,...z.deals[j]]:t<cut?[t,...a.deals[j]]:tape[j],mark=[t,...q.m[j]];
  assert(d[0]===t&&d.length>=6&&d[5]>=0);
  for(const r of [mark,d])assert(r[3]>0&&r[3]<=Math.min(r[1],r[4])&&r[2]>=Math.max(r[1],r[4]));
  m.set(t,mark);tick.set(t,d);
  if(t%FIVE===0&&!prior)v.set(t,[t,0,0,0,0,q.v[j/5]]);
  if(prior&&t>=sep-8*H){
   const u=(t-sep+8*H)/M;
   if(c.m[j].some((p,k)=>p!==a.m[u][k])||z.deals[j].some((p,k)=>Math.abs(p-a.deals[u][k])>1e-7))diff++;
  }
 }
 for(let t=from-8*H;t<to;t+=FIVE){
  five.set(t,aggregate(collect(m,t,M,5),t));
  if(t>=from&&t%H===0)hour.set(t,aggregate(collect(m,t,M,60),t));
  const sum=collect(tick,t,M,5).reduce((n,r)=>n+r[5],0);
  if(t<sep)v.set(t,[t,0,0,0,0,sum]);else assert(Math.abs(sum-v.get(t)[5])<.00001);
 }
 console.log(name,'overlap differences',diff,'rates',f.length);
 return {m,tick,v,hour,f,five}
});
const specs=read('spec/okx_public.json').instruments.data;
const lots=map(s=>{
 const a=specs.find(v=>v.instId===s.slice(0,-4)+'-USDT-SWAP');
 assert(a&&a.ctType==='linear'&&a.state==='live'&&+a.lever>=LEVER&&a.ctValCcy===s.slice(0,-4));
 const unit=a.ctMult*a.ctVal;
 return {contractStep:+a.lotSz,tick:+a.tickSz,step:+a.lotSz*unit,min:a.minSz*unit,max:a.maxMktSz*unit}
});
const tiers=map(s=>{const tier=read('inputs/'+ix(s)+'-tier.json').data[0];assert(tier.instFamily===ix(s)+'-USDT'&&+tier.tier===1&&+tier.maxLever>=LEVER);return tier});
const fundingStart=Math.max(...pairs.map(s=>x[s].f[0][0]));
const verified=Math.max(from,Math.ceil((fundingStart+H+8*H)/DAY)*DAY-8*H);
assert(fundingStart<=from-H);for(const s of pairs){
 const f=x[s].f;
 assert(f.every(([t,r],j)=>Number.isFinite(r)&&(!j||(t>f[j-1][0]&&t-f[j-1][0]<=8*H))));
 assert(f.at(-1)[0]>=to-8*H);
}
const stateTimes=new Map();
for(const s of pairs)for(const [t,rate] of x[s].f)if(t>=from&&t<to){
 if(!stateTimes.has(t))stateTimes.set(t,[]);
 stateTimes.get(t).push([s,rate,x[s].hour.get(t-H)[4]]);
}
function ema(hrs){const out=[hrs[0][4]];for(const h of hrs.slice(1))out.push(out.at(-1)+(h[4]-out.at(-1))*2/21);return out}
function adx(hrs){
 let up=0,down=0,range=0,avg=0;
 for(let j=1;j<hrs.length;j++){
  const a=hrs[j],b=hrs[j-1],u=a[2]-b[2],v=b[3]-a[3];
  const k=j<=14?1:13/14;
  up=up*k+(u>0&&u>v?u:0);down=down*k+(v>0&&v>u?v:0);
  range=range*k+Math.max(a[2],b[4])-Math.min(a[3],b[4]);
  if(j>=14){
   const dx=up+down?100*Math.abs(up-down)/(up+down):0;
   avg=j<=27?avg+dx/14:(avg*13+dx)/14;
  }
 }
 return avg;
}
function context(s,h){
 const b=x[s],hrs=Array.from({length:100},(_,i)=>b.hour.get(h-(100-i)*H));
 const window=hrs.slice(-24),last=hrs.at(-1)[4],amp=(Math.max(...window.map(r=>r[2]))-Math.min(...window.map(r=>r[3])))/last;
 const fourEnd=Math.floor(h/(4*H))*4*H;
 const closes=Array.from({length:24},(_,j)=>b.hour.get(fourEnd-((23-j)*4+1)*H)[4]);
 const strength=adx(hrs),dir=0;
 const mid=Math.floor((h+8*H)/DAY)*DAY-8*H;
 const prev=Array.from({length:24},(_,j)=>b.hour.get(mid-(24-j)*H));
 const intraday=hrs.slice(-24),four=Array.from({length:4},(_,j)=>b.hour.get(fourEnd-(4-j)*H));
 const bounds=rows=>[Math.min(...rows.map(z=>z[3])),Math.max(...rows.map(z=>z[2]))];
 const ma=ema(hrs);
 const direction=(v,w)=>v>0&&w>0?1:v<0&&w<0?-1:0;
 const c4=Array.from({length:24},(_,j)=>[0,0,0,0,closes[j]]),m4=ema(c4);
 return {hrs,dir,strength,amp,hr:direction(last-ma.at(-1),ma.at(-1)-ma.at(-4)),longer:direction(closes.at(-1)-m4.at(-1),m4.at(-1)-m4.at(-2)),pd:bounds(prev),day:bounds(intraday),four:bounds(four),ret:last/hrs.at(-25)[4]-1};
}
const ids=['FXG','PULL','SWEEP','LEVEL','RANK','MIX'];
const sigs=new Map(),price=[],series=pairs.map(s=>x[s]);
let ctx;
for(let t=from;t<to;t+=M){
 const rows=series.map(z=>z.m.get(t)),deals=series.map(z=>z.tick.get(t));
 assert(rows.every(r=>r&&r[0]===t)&&deals.every(r=>r&&r[0]===t));
 price.push({rows,deals,t});
 if(t%SPAN) continue;
 const h=Math.floor(t/H)*H;
 if(t===h)ctx=map(s=>context(s,h));
 const cands=Object.fromEntries(ids.map(id=>[id,[]])),trends=[];
 for(let j=0;j<pairs.length;j++){
  const s=pairs[j],b=x[s],e=ctx[s],h15=bars(b,t,SPAN,32);
  const vols=Array.from({length:21},(_,u)=>{const v=t-(21-u)*SPAN;return [v,[0,1,2].reduce((n,k)=>n+b.v.get(v+k*FIVE)[5],0)]});
  const p=derive(h15,e.hrs,vols),{atr,close,volumeRatio,trend}=p,last=h15.at(-1),prior=h15.at(-2);
  trends[j]={trend,close};
  if(e.amp<.03||atr/close<.0033||atr/close>.015||last[2]-last[3]>3*atr||volumeRatio<1.5)continue;
  const line=ema(h15),lastRate=b.f.findLast(([u])=>u<=t-H);
  assert(lastRate);const rate=lastRate[1];
  const dist=Math.max(.008,Math.min(.02,2*atr/close));
  const offer=(id,side)=>{
   if(!side||rate*side>=.0001)return;
   cands[id].push({j,s,side,close,dist,bar:t,entryType:p.entryType,align:e.longer===side,limits:[e.pd,e.four].map(q=>q[side>0?1:0]),score:2*side*e.longer+Math.sign((e.ret-ctx.BTCUSDT.ret)*side)+Math.min(1,volumeRatio/10)});
  };
  if(p.side){
   const d=p.side;
   offer('FXG',d);offer('RANK',d);
   // Distance from the prior-day / last complete 4h boundary to the entry, known at signal time.
   const room=[e.pd,e.four].map(r=>d*(r[d>0?1:0]/close-1));
   if(!room.some(v=>v>0&&v<Math.max(.029,2*dist+.0006)))offer('LEVEL',d);
  }
  const d=e.hr;
  const pull=d&&e.longer===d&&d*((d>0?prior[3]:prior[2])-line.at(-2))<=0&&
   d*(close-(d>0?prior[2]:prior[3]))>0&&d*(close-last[1])>0&&d*(close-line.at(-1))>0&&d*(close-line.at(-1))<=1.5*atr?d:0;
  const up=[e.pd,e.day].some(z=>last[3]<z[0]&&close>z[0]),dn=[e.pd,e.day].some(z=>last[2]>z[1]&&close<z[1]);
  const sweep=up===dn?0:up&&close>last[1]&&close>(last[2]+last[3])/2?1:dn&&close<last[1]&&close<(last[2]+last[3])/2?-1:0;
  offer('PULL',pull);offer('SWEEP',sweep);offer('MIX',e.strength>=25?pull:sweep);
 }
 cands.RANK.sort((a,b)=>b.score-a.score||a.j-b.j);
 sigs.set(t,{cands,trends});
}
const mon=t=>new Date(t+8*H).toISOString().slice(0,7);
function run(lo,hi,id,config,record=false){
 const {delay=1,cost=1,cap=2,lever=LEVER,wick=true,trade=true,worst=false}=config;
 const fee=.0006,sl=.0006*cost;
 let denied=0,zeroHit=0;const rejected={};let shock=100,shockAt=null,shockDetail=null,minHead=100,maxDirectional=0;
 let cash=100,eq=100,bottom=100,peak=100,dd=0,lowAt=lo,maxN=0,maxNAt=lo,minFree=100,blocked=0,openN=0,closed=0,w=0,liqGap=1;
 let on=0,used=0,stopN=0,pt=0,least=Infinity,pnl=0,feeTotal=0,funding=0,worstGapEq=100,failedAt=0,week={},entryMonths={},trades=[],curve=[];
 const pos=new Map(),usedSide=new Map(),taken={};
 const attempts=[],reserved=new Set(),skipped=new Set(),tried=new Set();
 let wait=null;
 function resolve(status,t) {wait.outcome=status;wait.done=t;wait=null}
 const mark=(r,adverse=false)=>cash+[...pos.values()].reduce((n,p)=>n+p.q*(r[p.j][adverse?(p.d>0?3:2):1]-p.entry),0);
 function measure(v,t){
  peak=Math.max(peak,v);dd=Math.max(dd,1-v/peak);if(v<bottom){bottom=v;lowAt=t}
  if(v<(config.percent ? .05*v:5)*(1+lever*(fee+sl))&&!pos.size&&!failedAt)failedAt=t;
 }
 function calc(p,raw){
  const fill=raw*(1-p.d*sl),f=Math.abs(p.q)*fill*fee,gross=p.q*(fill-p.entry);
  return {fill,f,gross,net:gross-p.fee-f+p.fund};
 }
 function close(p,raw,t,why){
  if(price[Math.floor((t-from-(t===hi?1:0))/M)].deals[p.j][5]===0)zeroHit++;const z=calc(p,raw);cash+=z.gross-z.f;feeTotal+=z.f;
  if(why.startsWith('SL'))stopN++;
  if(why==='TP'||why==='EARLY'){assert(z.net>=4);pt++;least=Math.min(least,z.net)}
  pnl+=z.net;closed++;w+=Number(z.net>0);pos.delete(p.j);
  if(record)trades.push({equity:p.pre,s:p.s,type:p.type,side:p.d,start:p.time,end:t,slip:Math.abs(p.q)*sl*(p.entry/(1+p.d*sl)+raw),bar:p.bar,entry:p.entry,needed:p.reach/p.entry,exit:z.fill,notional:p.N,margin:p.N/lever,contracts:p.contracts,net:z.net,fund:p.fund,fees:p.fee+z.f,why});
 }
 // Risk screen. Stop the path at a breach rather than assuming post-liquidation fills.
 let breach=null;
 function pressure(r,exec,t,key){
  const px=new Map();let balance=cash,req=0;
  for(const p of pos.values()){
   const m=r[p.j],z=key==='adverse'?(p.d===1?Math.max(m[3],p.stop):Math.min(m[2],p.stop)):m[key];
   px.set(p.j,z);
   balance+=p.q*(z-p.entry);
   req+=Math.abs(p.q)*z*(+tiers[p.s].mmr+fee);
  }
  minHead=Math.min(minHead,balance-req);
  if(balance>req)return false;
  breach={t,key,observedEquity:balance,maintenance:req};
  for(const p of pos.values()){
   const j=p.j,z=key==='adverse'?px.get(j)*exec[j][1]/r[j][1]:exec[j][key];
   close(p,z,t,'STRESS');
  }
  measure(cash,t);return true;
 }
 for(let t=lo;t<hi;t+=M){
  const i=(t-from)/M,bar=t-t%SPAN,{rows:r,deals}=price[i],sig=sigs.get(bar);
  const exec=trade?deals:r;
  if(record&&t%H===0)curve.push([t,mark(r)]);
  if(!wait&&!record&&!pos.size&&(t-bar>=5*M||!sig.cands[id].length)){t=bar+SPAN-M;continue}
  if(!wait&&!pos.size&&(t===lo||t-bar<delay*M||t-bar>=5*M||!sig.cands[id].length))continue;
  if(pos.size){
   for(const [s,rate,ref] of stateTimes.get(t)||[]){
    const p=pos.get(pairs.indexOf(s));
    if(!p||p.time>=t)continue;
    const delta=-p.q*rate*ref;p.fund+=delta;cash+=delta;funding+=delta;
   }
   measure(mark(r),t);
   if(pressure(r,exec,t,1))break;
   for(const p of pos.values()){
    const {d,j}=p,px=r[j][1],at=exec[j][1],ind=sig.trends[j],tick=lots[p.s].tick;
    const minute=config.protect==='minute'||(!config.protect&&d>0);
    const trigger=minute?px:bar>p.time?ind.close:null;
    if(!p.moved&&trigger!=null&&d*(trigger/p.entry-1)>=p.dist){
     const breakeven=(p.q*p.entry+p.fee-p.fund)/((p.q-Math.abs(p.q)*fee)*(1-d*sl));
     const extra=(breakeven/p.entry-1)*d+.0011;
     p.stop=(d>0?Math.ceil:Math.floor)(p.entry*(1+d*Math.max(.0025,extra))/tick)*tick;p.moved=true;
    }
    if(d*(px-p.stop)<=0)close(p,at,t,p.moved?'MOVE':'SL');
    else if(d*(px-p.take)>=0&&calc(p,at).net>=4)close(p,at,t,'TP');
    else if(config.early&&t>p.time&&d*(price[i-1].rows[j][d>0?2:3]/p.entry-1)>=1.5*p.dist&&d*(px/p.entry-1)<1.5*p.dist&&calc(p,at).net>=4)close(p,at,t,'EARLY');
    else if(bar>p.time&&ind.trend*d<0)close(p,at,t,'TURN');
    else if(t-p.time>=(config.hrs||12)*H)close(p,at,t,'TIME');
   }
   measure(mark(r),t);
  }
  if(pressure(r,exec,t,1))break;
  const normal=bar>lo&&t-bar>=delay*M&&t-bar<5*M?sig.cands[id]:[];
  if(wait&&t-wait.bar>=H)resolve('expired',t);
  const trigger=wait&&t>wait.armed&&price[i-1].rows[0][2]>=wait.line;
  const list=trigger?[...normal,{...wait.v,trigger:true}]:normal;
  for(const v of list){
   const {j,side:d,s,dist}=v;
   if((config.entryType&&v.entryType!==config.entryType)||(config.align&&!v.align))continue;
   const key=v.bar+'|'+d;
   if(v.trigger){
    if(!wait)continue;
    wait.trigger=t-M;
    if(pos.has(j)||pos.size>=cap||reserved.has(key)){resolve('occupied',t);continue}
    assert(t-v.bar<H&&t>wait.armed&&wait.v.side===-1);
   }else{
    if(rejected[j]===bar||pos.has(j)||taken[j]===bar||reserved.has(key)||pos.size>=cap||Math.abs(r[j][1]/v.close-1)>.005)continue;
    if(config.rebound&&j===0&&d===-1){
     if(tried.has(bar))continue;
     if(wait){skipped.add(bar);tried.add(bar);continue}
    }
   }
   if(config.side1&&[...pos.values()].some(u=>u.d===d))continue;
   const pre=mark(r),N=(config.percent ? .05*pre:5)*lever;let budget=N;const loss=dist+2*(config.surprise ? .0011 : (fee+sl));
   if(config.risk){
    const E=mark(r),active=[...pos.values()];
    const A=active.reduce((n,u)=>n+u.N*u.loss,0),gross=active.reduce((n,u)=>n+Math.abs(u.q)*r[u.j][1],0);
    const R=config.risk*E;budget=Math.max(0,Math.min(N,.01*R/loss,(.02*R-A)/loss,2*R-gross));
   }
   const lot=lots[s],entry=exec[j][1]*(1+d*sl),q=d*Math.floor(budget/entry/lot.step+1e-12)*lot.step,amt=Math.abs(q)*entry;
   if(Math.abs(q)<lot.min-1e-12||Math.abs(q)>lot.max){if(v.trigger)resolve('size',t);continue}
   const free=mark(r)-[...pos.values()].reduce((n,p)=>n+Math.abs(p.q)*r[p.j][1]/lever,0);
   if(mark(r)<=0||free<amt/lever+amt*fee+Math.max(0,(entry-r[j][1])*q)){blocked++;if(v.trigger)resolve('margin',t);continue}
   if(config.rebound&&j===0&&d===-1&&!v.trigger){
    assert(!wait&&!tried.has(bar));tried.add(bar);
    wait={bar,v,armed:t,line:v.close*1.008};attempts.push(wait);
    continue;
   }
   const stop=(d>0?Math.ceil:Math.floor)(entry*(1-d*dist)/lot.tick)*lot.tick;
   const take=(d>0?Math.floor:Math.ceil)(entry*(1+2*d*dist)/lot.tick)*lot.tick;
   assert(amt<=N+1e-6&&d*(entry-stop)>0);
   const B=(d*entry+fee*entry+4/Math.abs(q))/((d-fee)*(1-d*sl)),reach=Math.max(d*(B-entry),d*(take-entry));
   if(config.room&&v.limits.some(x=>d*(x-entry)>0&&d*(x-entry)<reach)){denied++;rejected[j]=bar;continue}
   if(exec[j][5]===0)zeroHit++;
   cash-=amt*fee;feeTotal+=amt*fee;
   pos.set(j,{j,d,s,pre,type:v.entryType,entry,q,loss,reach,N:amt,contracts:Math.round(Math.abs(q)/lot.step)*lot.contractStep,dist,stop,take,moved:false,time:t,fee:amt*fee,fund:0,bar:v.bar});
   taken[j]=v.bar;assert(!reserved.has(key));reserved.add(key);openN++;
   if(v.trigger){wait.raw=exec[j][1];wait.entry=entry;resolve('fill',t)}
   else if(wait&&(j===0||reserved.has(wait.bar+'|-1')))resolve(j===0?'btc-long':'eth-shared',t);
   const mo=mon(t);entryMonths[mo]=(entryMonths[mo]||0)+1;measure(mark(r),t);
  }
  if(pos.size){
   const expo=[...pos.values()].reduce((n,p)=>n+Math.abs(p.q)*r[p.j][1],0);
   const live=mark(r);if(expo>maxN){maxN=expo;maxNAt=t}
   minFree=Math.min(minFree,live-expo/lever);on++;used=Math.max(used,pos.size);
   // Simultaneous adverse shocks, before stops. No exact liquidation price is claimed.
   worstGapEq=Math.min(worstGapEq,live-expo*(.10+fee+sl));
   let netExpo=0,mm=0;
   for(const p of pos.values()){
    const n=p.q*r[p.j][1],tier=tiers[p.s];
    assert(p.contracts<=+tier.maxSz);
    netExpo+=n;mm+=Math.abs(n)*(+tier.mmr+fee);
   }
   const head=live-mm;
   minHead=Math.min(minHead,head);
   const direct=live-Math.abs(netExpo)*.1-expo*(fee+sl);
   if(direct<shock){shock=direct;shockAt=t;shockDetail=[live,expo,netExpo,pos.size,[...pos.values()].map(p=>p.s+(p.d>0?'+':'-'))]}
   maxDirectional=Math.max(maxDirectional,Math.abs(netExpo));
   liqGap=Math.min(liqGap,live/expo);
   if(pressure(r,exec,t+M-1,'adverse'))break;
   if(wick)for(const p of pos.values()){
    const {j,d}=p;
    if(d*(r[j][d>0?3:2]-p.stop)<=0){
     const basis=exec[j][1]/r[j][1];
     close(p,worst?(d>0?Math.min(p.stop*basis,exec[j][3]):Math.max(p.stop*basis,exec[j][2])):p.stop*basis,t+M-1,p.moved?'MOVE_TOUCH':'SL_TOUCH');
    }
   }
   measure(cash+[...pos.values()].reduce((n,p)=>n+p.q*(r[p.j][4]-p.entry),0),t+M-1);
   if(pressure(r,exec,t+M-1,4))break;
  }
 }
 for(const p of pos.values())close(p,(trade?price[(hi-from)/M-1].deals:price[(hi-from)/M-1].rows)[p.j][4],hi,'END');
 measure(cash,hi);assert(Math.abs(pnl+100-cash)<1e-6&&openN===closed);
 if(wait)resolve(breach?'stress-end':'period-end',hi);
 for(const a of attempts){
  assert(a.armed>=a.bar+M&&a.armed<a.bar+5*M&&a.done>=a.armed);
  if(a.outcome==='fill'){
   assert(a.trigger+M===a.done&&a.trigger>=a.armed&&a.done<a.bar+H);
   for(let time=a.armed;time<a.trigger;time+=M)assert(price[(time-from)/M].rows[0][2]<a.line);
   assert(price[(a.trigger-from)/M].rows[0][2]>=a.line);
   assert(price[(a.done-from)/M].deals[0][1]===a.raw);
   assert(trades.some(v=>v.s==='BTCUSDT'&&v.side===-1&&v.bar===a.bar&&a.done===v.start&&a.entry===v.entry));
  }
 }
 if(config.rebound)assert(attempts.filter(a=>a.outcome==='fill').length===trades.filter(v=>v.s==='BTCUSDT'&&v.side===-1).length)
 return {lo,hi,id,config,attempts,skipped:[...skipped],breach,denied,zeroHit,shock,shockAt,shockDetail,minHead,maxDirectional,cash,bottom,lowAt,dd,peak,pnl,openN,entryMonths,w,stopN,pt,least:Number.isFinite(least)?least:null,maxN,minFree,used,on,blocked,worstGapEq,liqGap,failedAt,feeTotal,funding,...(record?{trades,curve}:{})};
}



const earlier=JSON.parse(fs.readFileSync(base+'monthly.json','utf8'));
const starts=[from,aug,sep,cut,iso('11-01'),iso('12-01'),to];
const cases={recording:[iso('10-28'),iso('11-28')],continuous:[from,to],complete:[from,iso('12-01')]};
for(let j=0;j<6;j++)cases['month'+(j+7)]=starts.slice(j,j+2);
const all=[],rolling=[];
function checkPath(z){
 assert(z.trades.length===z.openN&&!z.zeroHit);
 assert(Math.abs(z.cash-100-z.trades.reduce((v,t)=>v+t.net,0))<1e-6);
 for(const t of z.trades){
  assert(t.margin<=.05*t.equity+1e-7 && .05*t.equity-t.margin<lots[t.s].step*t.entry/100+1e-7);
  assert(Math.abs((t.exit-t.entry)*t.side*t.notional/t.entry-t.fees+t.fund-t.net)<1e-6);
 }
}

const old=JSON.parse(fs.readFileSync(base+'crossmonth.json','utf8'));
for(const cost of [1,2]){
 const cfg={lever:100,hrs:12,cost,cap:2,rebound:true,early:true,percent:true};
 function test(lo,hi,term){
  const z=run(lo,hi,'FXG',cfg,true);checkPath(z);
  const {cash,dd,bottom,breach,w,pt,openN,pnl,feeTotal,entryMonths,funding,least,trades}=z;
  assert(Math.abs(feeTotal-trades.reduce((a,v)=>a+.0006*v.notional*(1+v.exit/v.entry),0))<1e-6);
  const item={term,cost,lo,hi,cash,dd,bottom,breach,w,pt,openN,pnl,feeTotal,entryMonths,funding,least,slippage:trades.reduce((a,v)=>a+v.slip,0),after60:cash+.6*feeTotal,after65:cash+.65*feeTotal,netWin65:trades.filter(v=>v.net+.65*v.fees>0).length};
  if(term==='rolling'){rolling.push(item);return}
  console.log(item);all.push({...item,trades});
 }
 for(const term of ['recording','complete','continuous'])test(...cases[term],term);
 for(let t=from;t+31*DAY<=to;t+=DAY)test(t,t+31*DAY,'rolling');
 const z=rolling.filter(v=>v.cost===cost);
 console.log('rolling',cost,z.length,z.filter(v=>v.breach).length,Math.max(...z.map(v=>v.openN)));
 for(const k of ['cash','after60','after65']){const vs=z.map(v=>v[k]).sort((a,b)=>a-b);console.log(k,vs[0],vs[Math.floor(vs.length/2)],vs.filter(v=>v>100).length,z.find(v=>v[k]===vs[0]).lo)}
}
fs.writeFileSync(base+'bitget-fees.json',JSON.stringify({all,rolling}));
