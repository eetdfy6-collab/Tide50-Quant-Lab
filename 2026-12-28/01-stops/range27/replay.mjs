// Paper replay. All times UTC+8. Only fully closed bars feed a decision.
import fs from 'node:fs';import assert from 'node:assert/strict';
import {pricePlan,resolveSignal} from '../reference/signals.mjs';
import * as analog from '../cloud/signals.mjs';import * as original from '../cloud/engine.mjs';
import * as standard from './shortBase.mjs';
const {pairs,H,M,DAY}=standard,Q=15*M,label='case',map=f=>Object.fromEntries(pairs.map(s=>[s,f(s)]));
const read=f=>JSON.parse(fs.readFileSync(new URL('../inputs/'+f+'.json',import.meta.url)));
const rules=read('rules'),snap=read('ledger'),lo=snap.start,hi=Math.floor(snap.last/M)*M;
const cn=t=>new Date(t+8*H).toISOString().slice(0,19).replace('T',' '),key=(s,t)=>s+'_'+cn(t),near=(a,b)=>assert(Math.abs(a-b)<1e-7);
const x=map(s=>{const r=read(s.slice(0,3));assert.equal(hi,r.end);const m=new Map(),tick=new Map(),hour=new Map(),five=new Map(),v=new Map();
 for(const [t,b] of r.hour)hour.set(t,[t,...b]);for(let i=0;i<r.m.length;i++){const t=r.start+i*M;m.set(t,[t,...r.m[i]]);tick.set(t,[t,...r.deals[i]]);}
 for(let t=r.start;t+5*M<=hi;t+=5*M){const a=Array.from({length:5},(_,i)=>m.get(t+i*M));five.set(t,[t,a[0][1],Math.max(...a.map(z=>z[2])),Math.min(...a.map(z=>z[3])),a[4][4]]);v.set(t,[t,0,0,0,0,a.reduce((n,r)=>n+tick.get(r[0])[5],0)]);}
 return {m,tick,hour,five,v,rates:new Map(r.fund)};});
function bars(b,t,q,n){return Array.from({length:n},(_,j)=>{const u=t-(n-j)*q,a=Array.from({length:q/M},(_,i)=>b.m.get(u+i*M));assert.equal(a.at(-1)[0]+M,u+q);return [u,a[0][1],Math.max(...a.map(p=>p[2])),Math.min(...a.map(p=>p[3])),a.at(-1)[4]];});}
const records=[],observations=[],data={directs:[],features:[],quality:[],gates:[]};
function five(ctx,id,n,y,t,edge,at,now,phase,net){
 assert(at===t+6*M&&Math.abs(x.ETHUSDT.m.get(at)[1]-now)<1e-7);
 const s=x.ETHUSDT,c=s.m.get(t-M)[4],half=(edge+c)/2;
 assert(edge>c);
 const levels=[],volumes=[];
 for(let j=0;j<5;j++){
  const u=t+j*M,r=s.m.get(u),v=s.tick.get(u);
  assert(r[0]===u&&v[0]===u&&u+M<=at-M&&v[5]>=0);
  levels.push(r[4]);volumes.push(v[5]);
 }
 const mask=levels.map(p=>p>=half),num=mask.filter(Boolean).length;
 const sum=a=>a.reduce((m,r)=>m+r,0);
 const all=sum(volumes),share=all?sum(volumes.filter((_,i)=>mask[i]))/all:null;
 const valid=volumes.every(v=>v>0);
 const price=levels[4]>=half&&now>=half;
 const alert=valid&&price&&(y==='P'||y==='T'&&num>=3||y==='V'&&share>=.5||!['V','T','P'].includes(y)&&num>=3&&share>=.5);
 const follow=valid&&levels[4]<half&&now<half&&num<3&&share<.5;
 const rec={...ctx,id,n,signal:cn(t),time:cn(at),phase,c,edge,half,num,share,last:levels[4],now,net,valid,price,alert,follow};
 observations.push(rec);return rec;
}
const memo=new Map(),decisions=[];
function environment(s,t){
 const h=Math.floor(t/H)*H,k=key(s,h);
 if(memo.has(k))return memo.get(k);
 const hist=coin=>Array.from({length:97},(_,j)=>{
  const r=x[coin].hour.get(h-(97-j)*H);
  assert(r&&r[0]===h-(97-j)*H&&r[0]+H<=t);return r;
 });
 const b=hist('BTCUSDT'),e=hist('ETHUSDT'),r=s==='BTCUSDT'?b:e;
 const side=(a,z)=>Math.sign(a.at(-1)[4]-a.at(-1-z)[4]);
 const both=z=>side(b,z)===side(e,z)?side(b,z):0;
 const dist=r.slice(-24).reduce((n,p,j)=>n+Math.abs(p[4]-r[j+72][4]),0);
 const eff=dist?Math.abs(r[96][4]-r[72][4])/dist:0;
 const amp=Array.from({length:4},(_,j)=>{
  const c=r.slice(1+j*24,25+j*24);return (Math.max(...c.map(p=>p[2]))-Math.min(...c.map(p=>p[3])))/c[0][1];
 });
 const current=amp.pop(),median=amp.sort((a,b)=>a-b)[1];
 const f={h:cn(h),d24:both(24),d72:both(72),d96:both(96),self:side(r,24),eff,current,median};
 memo.set(k,f);return f;
}
let pool=[];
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
function pass(ctx,id,n,s,t,when,dir,kind){
 assert(when>t);
 let z=environment(s,t),v=n[0],normal=z.current>=z.median;
 let yes=v==='U'||normal&&z.d96*dir>=0;
 if(kind==='fast'){
  assert(dir===-1&&s==='ETHUSDT');
  const hist=pool.filter(p=>p.j+180*M<t&&p.j>=t-43200*M);
  const lower=hist.reduce((s,p)=>s+p.down,0);
  if(n[1]==='C'||n[1]==='G'&&hist.length>=10&&2*lower<=hist.length)yes=false;
  Object.assign(z={...z},{priorN:hist.length,lower});
 }
 assert(typeof yes==='boolean');
 decisions.push({...ctx,id,n,s,signal:cn(t),when:cn(when),dir,kind,...z,yes});
 return yes;
}
const band=x=>x>=.01?'high':x<=.004?'low':'mid';
const direct=(s,i)=>i.type.B==='fast'&&!(s==='BTCUSDT'&&i.code.B<0);
const stamp=s=>Date.parse(s.replace(' ','T')+':00+08:00');
function calculate(t,lo,waiting,ctx,registry,regime){
 const hr=map(s=>Array.from({length:100},(_,j)=>x[s].hour.get(Math.floor(t/H)*H-(100-j)*H)));
 const plans=map(s=>pricePlan(bars(x[s],t,Q,32),hr[s]));
 const orig=map(s=>{
   const peer=pairs.find(v=>s!==v);
   assert(hr[s].at(-1)[0]+H<=t&&plans[s].rows.at(-1)[0]+Q===t);
   const vol=plans[s].needed&&t>lo?Array.from({length:21},(_,j)=>{const u=t-(21-j)*Q;return [u,[0,5,10].reduce((a,k)=>a+x[s].v.get(u+k*M)[5],0)];}):null;
   return resolveSignal(s,plans[s],hr[s],vol,plans[peer].trend,waiting,t>lo);
 });
 for(const s of pairs) {
  const i=orig[s],d=i.code.B,a=i.atr/i.close,group=band(a);
   if(i.type.B==='retest'&&i.origin==='breakout')i.extreme=plans[s].rows.at(-1)[d>0?2:3];
  if(t>lo)regime[s][group]++;
  if((i.type.B==='fast'||i.type.B==='breakout')&&!(s==='BTCUSDT'&&d<0)){
   const cut=Math.floor((t-Q)/H)*H;
   const window=hr[s].filter(x=>x[0]+H<=cut).slice(-24);
   assert(window.length===24&&window.at(-1)[0]+H===cut);
   if(s==='BTCUSDT'&&d===1)data.directs.push({...ctx,signal:cn(t),ratio:i.v,edge:i.edges.B,close:i.close,atr:i.atr,er:i.er});
   i.high=Math.max(...window.map(x=>x[2]));i.low=Math.min(...window.map(x=>x[3]));
   i.risk=Math.min(.02,Math.max(.008,2*i.atr/i.close));
   const room=d*((d>0?i.high:i.low)/i.close-1);
   i.crowded=room>0&&room<2*i.risk;
   const other=pairs.find(v=>v!==s);
   const cl=(coin,u)=>x[coin].m.get(u-M)[4];
   i.mom=[0,5,10].every(j=>d*(cl(s,t-j*M)-cl(s,t-(j+5)*M))>0);
   i.peer=d*(cl(other,t)-cl(other,t-Q))>0;
  }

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
   const origRow=plans[s].rows.findIndex(r=>r[0]+Q===from),rows=plans[s].rows;
   assert(origRow>=14&&origRow<31);
   const first=rows[origRow],atr0=rows.slice(origRow-13,origRow+1).reduce((u,r,j)=>u+Math.max(r[2],rows[origRow-14+j][4])-Math.min(r[3],rows[origRow-14+j][4]),0)/14;
   const size=at=>[1,2,3].reduce((u,j)=>u+x[s].v.get(at-j*5*M)[5],0);
   const impulse=d*(first[4]-edge)/atr0,stay=(last[4]-edge)/(first[4]-edge),volume=size(t)/size(from);
   assert(impulse>=.25-1e-8&&stay>0&&Number.isFinite(volume)&&last[0]+Q===t);
   i.power=impulse>=.5&&stay>=.5;i.dry=volume<=.5;
   data.features.push({...ctx,s,d,from:cn(from),signal:cn(t),edge,first:first[4],atr0,close:last[4],extreme:i.extreme,impulse,stay,volume,power:i.power,dry:i.dry});
   i.passQ=3*kept>=2*vol&&d*(i.close-a/vol)>0;
   i.passU=3*avg>=2*count&&d*(i.close-b/count)>0;
   data.quality.push({...ctx,k:key(s,t),s,d,from:cn(from),signal:cn(t),edge,atr:i.atr,extreme:i.extreme,close:i.close,minutes:count,kept:kept/vol,clock:avg/count,weighted:a/vol,flat:b/count,passQ:i.passQ,passU:i.passU});
  }
  if(!direct(s,i))continue;
  const r=plans[s].rows,last=r.at(-1),b=r.slice(-21,-1),edge=d>0?Math.max(...b.map(p=>p[2])):Math.min(...b.map(p=>p[3]));
  const atr=r.slice(-14).reduce((n,p,j)=>n+Math.max(p[2],r[j+17][4])-Math.min(p[3],r[j+17][4]),0)/14;
  near(edge,i.edges.B);near(atr,i.atr);
  assert(i.er>=.3&&i.v>=3&&i.trend===d&&d*(i.close-edge)>=.25*atr&&a>=.0025&&a<=.015&&t===i.bar);
  const k=key(s,t),item={...ctx,k,s,d,signal:cn(t),C:i.close,A:i.atr,atrPct:100*a,band:group,edge,advance:d*(i.close-edge)/i.atr,previous:d*(i.close-r.at(-5)[4])/i.atr,range:(last[2]-last[3])/i.atr,er:i.er,ratio:i.v};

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
  i.room=item.room;i.clear=item.clear;i.advance=item.advance;
  assert(!registry.has(k));registry.set(k,item);data.gates.push(item);
 }
 return {orig,signal:pairs.some(s=>orig[s].code.B)};
}
function select(v,orig,quotes){
 if(v==='K')return map(s=>{const i=orig[s];return i.type.B==='retest'&&i.origin==='breakout'?{...i,code:{}}:i;});
 if(v==='G')return map(s=>{const i=orig[s];return direct(s,i)&&i.advance<.5?{...i,code:{}}:i;});
 if(['Q','U'].includes(v))return map(s=>{
   const i=orig[s];return i.type.B==='retest'&&i.origin==='fast'&&!i['pass'+v]?{...i,code:{}}:i;
 });
 if(!['F','R'].includes(v))return orig;
 if(['F','C','R'].includes(v))return map(s=>{
  const i=orig[s];
  if(i.type.B!=='retest')return i;
  assert(['fast','breakout'].includes(i.origin));
  return v==='R'||(v==='F')===(i.origin==='fast')?{...i,code:{}}:i;
 });
 return map(s=>{
   const i=orig[s];
   if(!direct(s,i))return i;
   const d=i.code.B;
   const pass=v==='B'?i.room:i.clear!==false;
   return pass?i:{...i,code:{}};
 });
}

const closed=(s,t)=>{const row=x[s].m.get(t-M);assert(row&&row[0]+M===t);return row[4]};
function testWeak(s,p,t){
 const c=t-M,start=c-5*M;
 assert(start%(5*M)===0&&start>=p.firstR&&start-p.firstR<5*M);
 const close=closed(s,c),open=x[s].m.get(start)[1];
 return p.d*(close-open)<=0||p.d*(close/p.entry-1)<p.dist;
}
const tests=[],history=[],vols=[];
function burst(s,t){
 const vals=[];
 for(let j=0;j<25;j++){
  const stop=t-Q-j*H;
  const win=Array.from({length:12},(_,i)=>x[s].five.get(stop-H+5*M*i));
  if(!win.every(Boolean))return null;
  assert(win.at(-1)[0]+5*M===stop&&stop<=t-Q);
  vals.push((Math.max(...win.map(c=>c[2]))-Math.min(...win.map(c=>c[3])))/win[0][1]);
 }
 const cur=vals.shift();vals.sort((a,b)=>a-b);
 return [cur,(vals[11]+vals[12])/2];
}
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
 if(label!=='miss')tests.push({...ctx,id,n,s,kind,bar:cn(bar),setup:cn(i.start.B),t:cn(t),entry,q,goal,self,peer,sync,lead,high,target,space,narrow,status});
 return status;
}
function build(n,ctx,lo,hi){
 const v=n[0],e=n.endsWith('2')?stress:standard,d=e.create(lo,hi-lo),id=ctx.g+'_'+ctx.start.slice(0,10)+'_'+n;
 Object.assign(d,{orders:{},orderLog:[],unit:s=>rules[s].unit,deals:(s,t)=>x[s].tick.get(t),variant:'O',arm:'D',method:'A',allGuard:false,attempts:[],test:{},lastFlat:{},diag:[],peerChange,cool:{},deferred:{},decisions:[],closedPrice:closed,testWeak,blocks:{},delayLog:[]});
 if(label==='miss'){const day=days[+n.split('_')[1]];if(day)d.skip=dt(day);}
 d.mode2='G';d.rangeMode=n.replace('2','').slice(2);
 d.recordRange=(z,t,why)=>records.push({g:ctx.g,n,s:z.s,signal:cn(z.t),at:cn(t),why});
 d.five=(...args)=>five(ctx,id,n,d.mode2,...args);
 d.path='U';d.burst=burst;d.pass=(...args)=>pass(ctx,id,n,...args);
 d.logVol=(i,t,scale)=>vols.push({...ctx,n,id,signal:cn(i.bar),initial:cn(t),edge:i.edges.B,scale});
 d.filter=(...args)=>filter(ctx,id,'B'+n.slice(1),...args);
 d.logWatch=(p,t,why)=>history.push({...ctx,n,id,signal:cn(p.i.bar),initial:cn(p.t),finish:cn(t),edge:p.edge,initialPx:p.quote,close:p.i.close,atr:p.i.atr,why});

 return {n,v,e,d,meta:{...ctx,n,id},minutes:0,both:0,lever:0};
}

function peerChange(s,t){
 const peer=pairs.find(v=>v!==s),a=x[peer].m;
 return a.get(t-M)[4]/a.get(t-Q)[1]-1;
}
const ctx={g:'paper',start:cn(lo),end:cn(hi)},lg=build('LG',ctx,lo,lo+15*DAY).d,a=original.create(lo);
const envOnly=original.create(lo),gateLog=[];

let plan,inds,waiting={},baseWait={},registry=new Map(),regime=map(()=>({low:0,mid:0,high:0})),signals=[],checked=0;
// This interval must not activate the ETH fast-short branch. An incomplete 30d history cannot be used.
const passOriginal=lg.pass;lg.pass=(s,b,t,d,k)=>{assert.notEqual(k,'fast','30d history required');return passOriginal(s,b,t,d,k)};
for(let t=Math.ceil(lo/M)*M;t<hi;t+=M){
 if(!plan||t%Q===0){const bar=Math.floor(t/Q)*Q;
  plan=calculate(bar,lo,waiting,ctx,registry,regime);
  const hours=map(s=>Array.from({length:100},(_,j)=>x[s].hour.get(Math.floor(bar/H)*H-(100-j)*H)));
  const plans=map(s=>analog.pricePlan(bars(x[s],bar,Q,32),hours[s]));
  inds=map(s=>{let peer=pairs.find(z=>z!==s),b=plans[s];const vol=b.needed?Array.from({length:21},(_,j)=>{const u=bar-(21-j)*Q;return [u,Array.from({length:15},(_,k)=>x[s].tick.get(u+k*M)[5]).reduce((u,v)=>u+v)]}):null;
   const i=analog.resolveSignal(s,b,hours[s],vol,plans[peer].trend,baseWait,bar>lo),v=plan.orig[s];assert.deepEqual(i.code,v.code);assert.deepEqual(i.type,v.type);checked++;
   if(i.code.B||baseWait[s])signals.push({s,bar:cn(bar),edge:i.edges.B||baseWait[s]?.edge,close:i.close,ratio:i.v,er:i.er,kind:i.type.B||'pending',origin:v.origin,extreme:v.extreme,dir:i.code.B,trend:i.trend,section:environment(s,bar)});return i;});
 }
 const quotes=map(s=>({price:x[s].m.get(t)[1],trade:x[s].tick.get(t)[1],ts:t})),candles=map(s=>x[s].m.get(t-M));
 const rates=pairs.filter(s=>x[s].rates.has(t)).map(s=>({s,rate:x[s].rates.get(t),price:x[s].m.get(t-M)[4],t}));
 const screened=map(s=>{const i=inds[s];if(!i.code.B)return i;
   const env=environment(s,i.bar),direction=env.d96*i.code.B>=0,volatility=env.current>=env.median;
   assert(!(i.type.B==='fast'&&s==='ETHUSDT'&&i.code.B===-1));
   if(t%Q===M)gateLog.push({s,bar:cn(i.bar),direction,volatility});
   return direction&&volatility?i:{...i,code:{}};});
 original.tick(envOnly,{t,quotes,candles,inds:screened,rules,rates});
 original.tick(a,{t,quotes,candles,inds,rules,rates}); standard.tick(lg,{t,quotes,candles,inds:plan.orig,rules,rates});
 assert(!a.complete&&!lg.complete);
}

const report=d=>({eq:d.eq,closed:d.closed,dd:d.dd,ledger:d.ledger.map(z=>({...z,time:cn(z.t)})),open:Object.keys(d.positions)});
const result={envOnly:report(envOnly),gateLog,checked,signals,decisions,tests,delays:lg.delayLog,cloudProxy:report(a),LG:report(lg)};
fs.writeFileSync(new URL('../replay.json',import.meta.url),JSON.stringify(result,null,2));
console.log(checked,signals.length,signals.map(q=>[q.s,q.bar,q.kind,q.origin,q.extreme]));console.log('pass',decisions,'delays',lg.delayLog,'other',tests);
for(const [k,z]of Object.entries({original:a,LG:lg}))console.log(k,z.eq,z.ledger.map(o=>[cn(o.t),o.action,o.fill,o.net]));
