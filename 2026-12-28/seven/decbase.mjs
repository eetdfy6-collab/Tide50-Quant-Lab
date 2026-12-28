// Local history only. One independent cash ledger per experiment and time window.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {pricePlan,resolveSignal} from '../combined/reference/origin.mjs';
import {M,H,Q,DAY,begin,until,x,pairs,cn,funds,lots,tiers,bars} from '../combined/fade/valid.mjs';
import * as standard from './fees1.mjs';
import * as stress from './fees2.mjs';import * as worst from './fees3.mjs';
const label=['years','miss','y23','y24','carry','next','winter','recent','jan','early','holdMay','holdNew','holdOct','hold23','janfeb','march24','april24','may24','june24','july','august','sept','outside','hold','month'].find(k=>process.argv.includes('--'+k))||'main';
const dt=s=>Date.parse(s+'T00:00:00+08:00'),key=(s,t)=>s+'_'+cn(t),map=f=>Object.fromEntries(pairs.map(s=>[s,f(s)]));
const rules=map(s=>({...lots[s],minqty:lots[s].min,maxqty:lots[s].max,maxLever:+tiers[s].maxLever,unit:lots[s].step/lots[s].contractStep}));

const rounded=(p,tick,up)=>Number(((up?Math.ceil:Math.floor)(p/tick)*tick).toPrecision(13));
const read=f=>JSON.parse(fs.readFileSync(f)),near=(a,b)=>assert(Math.abs(a-b)<1e-7,[a,b]);
const compare=false;
const prior=compare?read('ref/'+label+'.json'):{accounts:[],trades:[]};
const data={trials:[],events:[],attempts:[],probes:[],directs:[],diag:[],features:[],orders:[],quality:[],blocks:[],delayed:[],choices:[],mom:[],accounts:[],trades:[],gates:[],regimes:[],matched:0,matchedTrades:0};
const intervals=[];
if(label==='miss'){intervals.push(['miss',dt('2025-01-01'),dt('2026-12-01')])}
else if(label==='y23'||label==='y24'){
 const folders=label==='y23'?['room/jan','flow/march','waves/holdMay','tap/holdNew','edgeLong/holdOct','momentum/hold23']:['janfeb','march24','april24','may24','june','july','august','fresh','outside','reserve'];
 const start=dt(label==='y23'?'2023-01-05':'2024-01-01'),stop=dt(label==='y23'?'2023-12-31':'2025-01-01');
 for(const s of pairs){
  const b=x[s];let prev=start;
  for(const folder of folders){
   const p=read(folder+'/'+s.slice(0,3)+'.json');
   assert(p.start+8*H===prev);
   for(let j=0;j<100;j++){
    const t=prev+(j-100)*H,r=[t,...p.warm[j]];
    if(b.hour.has(t))assert.deepEqual(r,b.hour.get(t));else b.hour.set(t,r);
   }
   for(let t=p.start;t<p.end;t+=M){
    const k=(t-p.start)/M;
    for(const [field,arr] of [['m',p.m],['tick',p.deals]]){
     const row=[t,...arr[k]];
     if(b[field].has(t))assert.deepEqual(row,b[field].get(t));else b[field].set(t,row);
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
   for(const [t,rate] of p.f)if(t>=start){
    if(!funds.has(t))funds.set(t,[]);
    const old=funds.get(t).find(r=>r.s===s);
    if(old){near(old.rate,rate);continue;}
    funds.get(t).push({s,rate,price:b.m.get(t-M)[4]});b.f.push([t,rate]);
   }
   prev=p.end;
  }
  assert(prev===stop);
 }
 for(let j=start;j<=stop;j+=8*H)assert(funds.get(j).length===2);
 intervals.push([label,start,stop]);
 const year=label==='y23'?2023:2024;
 intervals.push(['align'+year,dt(year+'-01-05'),dt(year+'-12-01')]);
 for(let j=0;j<12;j++){
  const u=i=>Date.UTC(year,i,1)-8*H;
  if(u(j)>=start&&u(j+1)<=stop)intervals.push(['month',u(j),u(j+1)]);
 }
}else if(label==='years'){
 intervals.push(['y25',dt('2025-01-01'),dt('2026-01-01')],['y26',dt('2026-01-01'),dt('2026-12-01')]);
 for(const year of [2025,2026])intervals.push(['align'+year,dt(year+'-01-05'),dt(year+'-12-01')]);
}else if(label==='carry'){
 assert(begin===dt('2025-01-01'));assert(until>=dt('2026-12-26'));intervals.push(['carry',begin,dt('2026-12-01')],['y25',begin,dt('2026-01-01')],['y26',dt('2026-01-01'),dt('2026-12-01')],['recent',dt('2026-12-01'),dt('2026-12-26')]);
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
}else if(label==='winter'){
 intervals.push(['early22',begin,until]);
 for(const [lo,hi] of []){
  assert(lo>=begin&&hi<=until&&lo<hi);intervals.push(['winter',lo,hi])
 }
}else if(label==='recent'){assert(until>=dt('2026-12-26'));intervals.push(['recent',dt('2026-12-01'),dt('2026-12-26')]);}else if(label==='month'){
 for(let j=0;j<23;j++){
  const u=i=>Date.UTC(2025,i,1)-8*H;
  intervals.push(['month',u(j),u(j+1)]);
 }
}else{
 const periods=label==='main'?[['dev',begin,dt('2026-01-01')],['check',dt('2026-01-01'),dt('2026-12-01')],['recent',dt('2026-12-01'),until]]:[[label,begin,until]];
 for(const [g,a,b] of periods)for(let t=a;t+15*DAY<=b;t+=15*DAY)intervals.push([g,t,t+15*DAY]);
}
if(label==='main'){
  assert(until>=dt('2026-12-26'));
  intervals.push(['last',dt('2026-12-16'),dt('2026-12-26')]);
 }
const micro=process.argv.includes('--micro'),tape=micro?read('flow/book.json'):{};
const observations=[];
const runs=['LGguard', 'LGtriple'].flatMap(n=>[n,n+'2',n+'3']);
const records=[],candidates=[];
function boxes(t,lo,g,roll){
 const out={};
 for(const s of pairs){
  const r=roll[s],b=x[s].m;
  if(t===lo)continue;
  let high=-Infinity,low=Infinity;
  for(let j=t-Q;j<t;j+=M){
   const k=b.get(j);high=Math.max(high,k[2]);low=Math.min(low,k[3]);
  }
  const open=b.get(t-Q)[1],close=b.get(t-M)[4],v={open,high,low,close};
  if(r.length===96){
   const H=Math.max(...r.map(y=>y.high)),L=Math.min(...r.map(y=>y.low)),mid=(H+L)/2;
   const dir=low<L&&high<=H&&L<close&&close<mid?1:high>H&&low>=L&&mid<close&&close<H?-1:0;
   if(dir){
    let dist=0,turn=0,prev=r[0].open;
    for(let k=3;k<96;k+=4){
     const u=r[k].close;dist+=Math.abs(u-prev);turn+=+((u>=mid)!==(prev>=mid));prev=u;
    }
    const er=dist?Math.abs(prev-r[0].open)/dist:0;
    const arr=r.slice(-14).concat([v]);let atr=0;
    for(let k=1;k<=14;k++)atr+=Math.max(arr[k].high,arr[k-1].close)-Math.min(arr[k].low,arr[k-1].close);
    const z={s,t,dir,edge:dir>0?L:H,mid,H,L,low,high,close,atr:atr/14,er,turn,range:er<=.25&&turn>=2};
    out[s]=z;candidates.push({g,...z,t:cn(t)});
   }
   r.shift();
  }
  r.push(v);
 }
 return out;
}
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
let pool=[],cold=[];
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
 const tag=n.replace(/[23]$/,'').slice(2);
 if(tag==='align')yes=normal&&z.d96*dir>0;
 if(tag==='nodir')yes=normal;
 if(true)yes=yes&&z.d24*dir>=0;
 if(tag==='flex')yes=yes||z.d96*dir>0;
 if(tag==='free')yes=z.d96*dir>=0;
 if(kind==='fast'&&dir<0){
  assert(dir===-1&&s==='ETHUSDT');
  const hist=(tag==='start'?cold:pool).filter(p=>p.j+180*M<t&&p.j>=t-43200*M);
  const lower=hist.reduce((s,p)=>s+p.down,0);
  if(n[1]==='C'||tag!=='noeth'&&n[1]==='G'&&hist.length>=10&&2*lower<=hist.length)yes=false;
  Object.assign(z={...z},{priorN:hist.length,lower});
 }
 assert(typeof yes==='boolean');
 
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
 


 const extras={};
 if(t>lo)for(const s of pairs){
  const i=orig[s],r=plans[s].rows,l=r.at(-1),q=r.slice(-5,-1),ph=plans[pairs.find(o=>o!==s)].rows;
  const cl=i.close,a=i.atr,day=hr[s].at(-24)[1],both=ph.at(-1)[4]>ph.at(-5)[4]&&cl>r.at(-5)[4];
  const wasOff=i.code.B===1&&['fast','breakout'].includes(i.type.B);
  assert(l[0]+Q===t&&l[4]===cl&&hr[s].at(-1)[0]+H<=t);
  if(i.code.B&&!wasOff||!a||a/cl<.0025||a/cl>.015)continue;
  function emit(n,kind,edge){
    if(extras[n]?.[s]&&extras[n][s]!==orig[s])return;
    extras[n]??={...orig};
    extras[n][s]={...i,code:{B:1},type:{B:kind},start:{B:t},edges:{B:edge}};
  }
  const hourHigh=Math.max(...q.map(z=>z[2]));
  const impulse=cl>hourHigh&&both&&cl>day&&cl-l[1]>=.5*a&&l[2]-cl<=.25*a;
  // high of 24 consecutive, completed hours prior to the signal bar, plus any completed 15 min remainder.
  const cut=Math.floor((t-Q)/H)*H;
  const window=hr[s].filter(z=>z[0]+H<=cut).slice(-24);
  assert(window.length===24&&window.at(-1)[0]+H===cut);
  const edge=Math.max(...window.map(z=>z[2]),...q.filter(z=>z[0]>=cut).map(z=>z[2]));
  const volume=u=>[0,5,10].reduce((m,k)=>m+x[s].v.get(u+k*M)[5],0);
  function ratio(u){
   const v=Array.from({length:20},(_,j)=>volume(u-Q-j*Q)).sort((a,b)=>a-b);
   return v[9]+v[10]>0?2*volume(u)/(v[9]+v[10]):0;
  }

  if(s==='ETHUSDT'&&!wasOff&&cl<cprev2()&&ph.at(-1)[4]<ph.at(-5)[4]&&cl<day){
    const base=Math.min(...q.map(m=>m[3])),support=Math.min(...window.map(m=>m[3]),...q.filter(m=>m[0]>=cut).map(m=>m[3]));
    const sell=(key,kind,price)=>{
     if(extras[key]?.[s]&&extras[key][s]!==orig[s])return;
     extras[key]??={...orig};extras[key][s]={...i,code:{B:-1},type:{B:kind},start:{B:t},edges:{B:price}};
    };
    if(cl<base&&l[1]-cl>=.5*a&&cl-l[3]<=.25*a&&ratio(t-Q)>=3){
      sell('down','impulse',base);
      if(cl<support){
       sell('deep','impulse',base);
       for(const k of ['regime','quiet','confirm'])sell(k,'impulse',base);
       extras.confirm[s].floor=support;
       if(ph.at(-1)[4]<Math.min(...ph.slice(-5,-1).map(b=>b[3])))for(const k of ['btclow','doublegate'])sell(k,'impulse',base);
       if(i.trend<0&&plans['BTCUSDT'].trend<0)sell('aligned','impulse',base);
      }
    }
    if(i.trend<0&&cl<base&&q[3][4]>q[0][1]&&ratio(t-Q)>=2)sell('drift','renew',base);
    if(cl<l[1])for(let j=1;j<=4&&t-lo>j*Q;j++){
     const bar=r.at(-1-j),u=Math.floor(bar[0]/H)*H;
     const past=hr[s].filter(w=>w[0]+H<=u).slice(-24);
     const price=Math.min(...past.map(k=>k[3]),...r.filter(k=>k[0]>=u&&k[0]<bar[0]).map(k=>k[3]));
     if(bar[4]>=price||bar[1]<price||cl>=price||l[2]<price-.25*a||l[2]>price+.5*a)continue;
     if(r.some(k=>k[0]>bar[0]&&k[0]<l[0]&&k[2]>=price-.25*a))continue;
     sell('bounce','touch',price);if(ratio(bar[0])>=3)sell('bouncevol','touch',price);
     break;
    }
  }
  function cprev2(){return r.at(-5)[4];}
  if(wasOff){
    if(cl>edge&&both&&ratio(t-Q)>=3)emit('release','release',edge);
    continue;
  }
  if(impulse){
    emit('impulse','impulse',hourHigh);
    const loud=ratio(t-Q)>=3;
    if(cl>edge)emit('high','impulse',hourHigh);
    if(loud)emit('volume','impulse',hourHigh);
    if(loud&&cl>edge){emit('strong','impulse',hourHigh);emit('bilateral','impulse',hourHigh);if(i.trend>0&&plans[pairs.find(k=>k!==s)].trend>0)emit('aligned','impulse',hourHigh);emit('both','impulse',hourHigh);}
  }
  if(i.trend>0&&cl>day&&both&&cl>hourHigh&&q[3][4]<q[0][1]&&ratio(t-Q)>=2){
   emit('renew','renew',hourHigh);emit('both','renew',hourHigh);
  }
  // First retest of the same frozen level after a qualifying breakout.
  if(!both||cl<=l[1]||cl<=day||t-lo<=Q)continue;
  for(let j=1;j<=4&&t-lo>j*Q;j++){
   const z=r.at(-1-j),stop=z[0],u=Math.floor(stop/H)*H;
   const past=hr[s].filter(w=>w[0]+H<=u).slice(-24);
   const level=Math.max(...past.map(k=>k[2]),...r.filter(k=>k[0]>=u&&k[0]<stop).map(k=>k[2]));
   if(z[4]<=level||z[1]>level||cl<=level||l[3]>level+.25*a||l[3]<level-.5*a)continue;
   if(r.some(k=>k[0]>stop&&k[0]<l[0]&&k[3]<=level+.25*a))continue;
   if(stop<lo)continue;
   emit('touch','touch',level);
   if(ratio(stop)>=3){emit('touchvol','touch',level);emit('both','touch',level);}
   break;
  }
 }
 return {orig,extras,signal:pairs.some(s=>orig[s].code.B)||Object.keys(extras).length>0};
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
 assert(bar<t&&['pullback','tap','retest','fast','breakout','upturn','snap','holdhi'].includes(kind)&&q>0);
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
 if(false)tests.push({...ctx,id,n,s,kind,bar:cn(bar),setup:cn(i.start.B),t:cn(t),entry,q,goal,self,peer,sync,lead,high,target,space,narrow,status});
 return status;
}
function build(n,ctx,lo,hi){
 const v=n[0],e=n.endsWith('3')?worst:n.endsWith('2')?stress:standard,d=e.create(lo,hi-lo),id=ctx.g+'_'+ctx.start.slice(0,10)+'_'+n;
 Object.assign(d,{orders:{},orderLog:[],unit:s=>rules[s].unit,deals:(s,t)=>x[s].tick.get(t),variant:'O',arm:'D',method:'A',allGuard:false,attempts:[],test:{},lastFlat:{},diag:[],peerChange,cool:{},deferred:{},decisions:[],closedPrice:closed,testWeak,blocks:{},delayLog:[]});
 if(label==='miss'){const day=days[+n.split('_')[1]];if(day)d.skip=dt(day);}
 d.mode2='G';d.rangeMode='';d.tag=n.replace(/[23]$/,'').slice(2);d.cancelled=[];d.groups={};d.obs={firstLow:50,same:false};let a=new Date(lo+8*H);d.firstEnd=Date.UTC(a.getUTCFullYear(),a.getUTCMonth()+1,1)-8*H;if(d.tag==='direct')d.variant='I';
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
 r.earlyDelta=r.early-z.net;r.weakDelta=r.weakCash-z.net;
 return r;
}

function resolve(st,t,quotes,candles,inds,final=false){
 const {d,e}=st,before=Object.keys(d.positions).length;
 const hits=e.matchOrders(d,t,quotes,candles,inds,final);
 if(hits){
  assert(before+hits<=2);
  if(!before)st.minutes++;
  if(before+hits===2)st.both++;
 }
}

function record(st,hi,table,registry){
 const {d,e,n,meta,v}=st;
 assert(!d.complete&&d.count===(hi-d.start)/M);
 resolve(st,hi,null,map(s=>x[s].m.get(hi-M)),null,true);assert(!Object.keys(d.orders).length);
 d.quotes=map(s=>({price:x[s].m.get(hi-M)[4],trade:x[s].tick.get(hi-M)[4],ts:hi}));
 for(const r of funds.get(hi)||[])e.settle(d,{...r,t:hi});
 e.finish(d,hi,meta.g==='month'?'月末结算':'miss y23 y24 years'.split(' ').includes(label)?'期末结算':label==='carry'?'期末结算':label==='next'?'观察截止':label==='winter'?'完整段到期':label==='recent'?'25 天到期':meta.g==='last'?'10 天到期':label==='month'?'月末结算':'15 天到期');e.check(d);
 assert(d.closed===d.entries&&!d.gaps&&!d.fallback);
 const local=[];
 for(const z of d.ledger.filter(r=>r.net!==null)){
  const o=d.ledger.find(a=>a.net===null&&a.n===z.n);
  
  assert(o.t>=o.signal+M&&o.margin<=.05*o.eqBefore+1e-7);
  const k=key(o.s,o.signal);
  if(z.reason==='主动止盈'||z.reason==='提前止盈')assert(z.net>=o.goal-1e-7);
  const posted=d.orderLog.find(a=>a.s===o.s&&a.fillMinute===o.t&&a.signal===o.signal);
  const entryRaw=posted?posted.limit:x[o.s].tick.get(o.t)[1],exitRaw=z.t===hi?x[o.s].tick.get(hi-M)[4]:x[o.s].tick.get(z.t)[1];
  const gross=o.q*(exitRaw-entryRaw),slip=gross-o.q*(z.fill-o.fill);
  const f=x[o.s].f.filter(([t])=>t>o.t&&t<=z.t).reduce((u,[t,r])=>u-(e===standard?o.q*r:Math.abs(o.q*r)*(e===stress?2:3))*x[o.s].m.get(t-M)[4],0);
  near(z.fund,f);near(z.net,gross-slip-z.fee-o.fee+z.fund);
  assert(z.t>o.t);
  const fact=registry.get(k);
  if(o.reason==='fast'){
   assert(fact);
  }
  const extra=o.reason==='fast'&&(v==='unused')?audit(o,z,fact,hi,e):{};
  if(o.reason==='retest'){
   extra.origin=table.get(o.signal)[o.s].origin;
   assert(['fast','breakout'].includes(extra.origin));
  }
  local.push({...meta,...extra,seq:o.n,anchor:o.anchor,edge:o.edge,finalStop:z.finalStop,firstMark:z.firstMark,firstTrade:z.firstTrade,k,s:o.s,d:Math.sign(o.q),q:o.q,setup:cn(o.setup),signal:cn(o.signal),entry:cn(o.t),exit:cn(z.t),type:o.reason,why:z.reason,entryPrice:o.fill,exitPrice:z.fill,entryRaw,exitRaw,stop:o.stop,take:o.take,goal:o.goal,eq:o.eqBefore,margin:o.margin,gross,slip,fee:o.fee+z.fee,fund:z.fund,net:z.net,fixed:5*z.net/o.margin});
 }
 if(compare&&v==='A'){
  const {id}=meta;
  const a=prior.accounts.find(v=>v.id===id),prev=prior.trades.filter(r=>r.id===id);
  near(a.net,d.eq-50);near(a.dd,d.dd*100);assert.equal(prev.length,local.length);
  prev.forEach((r,i)=>{
   const z=local[i];
   for(const j of ['s','k','d','entry','exit','type','why'])assert.equal(r[j],z[j]);
   for(const j of ['entryPrice','exitPrice','net','slip','fund','fee','margin'])near(r[j],z[j]);
   data.matchedTrades++;
  });
  data.matched++;
 }
 const ret=local.filter(z=>z.type==='fast'),sum=(a,k)=>a.reduce((b,z)=>b+z[k],0);
 near(sum(local,'net'),d.eq-50);
 data.accounts.push({...meta,obs:d.obs,groups:d.groups,cancelled:d.cancelled,count:d.entries,win:d.wins,net:d.eq-50,eq:d.eq,dd:d.dd*100,low:d.low,fee:d.fees,slip:sum(local,'slip'),fund:d.funding,reb:d.eq+.65*d.fees,tp:local.filter(z=>z.why==='主动止盈').length,earlier:local.filter(z=>z.why==='提前止盈').length,fast:ret.length,fastWins:ret.filter(z=>z.net>0).length,fastNet:sum(ret,'net'),fastFee:sum(ret,'fee'),fastSlip:sum(ret,'slip'),fastFund:sum(ret,'fund'),held:st.minutes,dual:st.both,samples:d.count,maxLev:st.lever});
 data.trades.push(...local);
 for(const p of d.attempts)data.attempts.push({...meta,...p,at:cn(p.at),t:cn(p.t)});
 for(const r of d.diag)data.diag.push({...meta,...r,at:cn(r.at),signal:cn(r.signal),stamp:r.stamp?cn(r.stamp):null});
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

 for(const r of Object.values(d.blocks))data.blocks.push({...meta,...r,stamp:cn(r.stamp),at:cn(r.at),signal:cn(r.signal)});
 for(const r of d.delayLog){
  if(r.reason==='fill')assert(local.some(z=>z.s===r.s&&z.signal===cn(r.signal)&&z.entry===cn(r.at)&&z.type==='retest'));
  data.delayed.push({...meta,...r,at:cn(r.at),signal:cn(r.signal)});
 }
 for(const r of d.decisions)data.choices.push({...meta,...r,entry:cn(r.entry),first:cn(r.first),at:cn(r.at),signal:cn(r.signal)});

}
// Called only when the first 5m candle has fully closed. No future-bar filter.
function inspect(at,ctx,register){
 const t=at-5*M,a=x.BTCUSDT,hour=Math.floor(t/H)*H;
 const hr=Array.from({length:100},(_,j)=>a.hour.get(hour-(100-j)*H));
 const h=hr.slice(-24),hi=Math.max(...h.map(p=>p[2])),lo=Math.min(...h.map(p=>p[3])),cl=hr.at(-1)[4];
 if(cl<=lo+.65*(hi-lo))return;
 const ema=[hr[0][4]];
 for(const p of hr.slice(1))ema.push(ema.at(-1)+2/21*(p[4]-ema.at(-1)));
 if(cl<=ema.at(-1)||ema.at(-1)<=ema.at(-4))return;
 const r=bars(a,t,Q,20);
 assert(r.length===20&&r.at(-1)[0]+Q===t&&hr.at(-1)[0]+H<=t);
 const atr=r.slice(-14).reduce((u,p,j)=>u+Math.max(p[2],r[j+5][4])-Math.min(p[3],r[j+5][4]),0)/14;
 const edge=Math.max(...r.map(p=>p[2])),z=a.five.get(t),close=z[4],range=z[2]-z[3],pre=close<=edge;
 assert(z[0]+5*M===at);
 const prev=r.at(-1)[4];
 if(prev<edge&&z[1]<edge&&z[2]>=edge&&close<=edge&&close>=edge-atr&&atr/prev>=.0033&&atr/prev<=.015)
  register({tap:true,at,time:at,close,initial:close,edge,atr,shallow:close>=edge-.25*atr,vol:a.v.get(t)[5],ratio:null});
 if(atr/close<.0033||atr/close>.015||range<=0||range>3*atr||z[2]-close>.25*range||close<edge-.25*atr||close>edge+atr)return;
 const risk=Math.min(.02,Math.max(.008,2*atr/close));
 if(hi>close&&hi/close-1<2*risk)return;
 const volumes=r.map(p=>[0,5,10].reduce((n,k)=>n+a.v.get(p[0]+k*M)[5],0)).sort((a,b)=>a-b);
 const med=(volumes[9]+volumes[10])/2,ratio=3*a.v.get(t)[5]/med;
 assert(med>0&&Number.isFinite(ratio));
 if(ratio<1.5)return;
 data.probes.push({...ctx,time:cn(at),pre,edge,atr,close,ratio,touch:z[2]>=edge});
 return {at,time:at,edge,atr,close,ratio,pre};
}
// Walk forward. A level belongs to one episode and cannot change on a later test.
const btc=x.BTCUSDT,trendCache=new Map();
function bullish(t){
 const end=Math.floor(t/H)*H;
 if(trendCache.has(end))return trendCache.get(end);
 const r=Array.from({length:100},(_,j)=>btc.hour.get(end-(100-j)*H)),h=r.slice(-24);
 assert(r.at(-1)[0]+H===end);
 const hi=Math.max(...h.map(v=>v[2])),lo=Math.min(...h.map(v=>v[3])),cl=h.at(-1)[4];
 const ema=[r[0][4]];
 for(const p of r.slice(1))ema.push(ema.at(-1)+2/21*(p[4]-ema.at(-1)));
 const up=cl>lo+.65*(hi-lo)&&cl>ema.at(-1)&&ema.at(-1)>ema.at(-4);
 trendCache.set(end,up);return up;
}
function step(w,at,ctx){
 const t=at-5*M,z=btc.five.get(t),close=z[4];
 assert(z[0]===t&&t% (5*M)===0);
 if(!w.p){
  if(!bullish(t))return;
  const edge=Math.max(...Array.from({length:60},(_,j)=>btc.five.get(t-(j+1)*5*M)[2]));
  if(z[1]>=edge||z[2]<edge)return;
  const u=Math.floor(t/Q)*Q,rows=bars(btc,u,Q,15);
  assert(rows.length===15&&rows.at(-1)[0]+Q===u);
  const atr=rows.slice(1).reduce((a,p,j)=>a+Math.max(p[2],rows[j][4])-Math.min(p[3],rows[j][4]),0)/14;
  const v=atr/rows.at(-1)[4];
  if(v<.0033||v>.015||close<edge-atr||close>edge+.25*atr)return;
  let formed=t-M;
  while(formed>=t-300*M&&btc.m.get(formed)[2]!==edge)formed-=M;
  assert(formed>=t-300*M);
  w.p={edge,atr,formed,first:at,last:at,min:close,armed:false,depths:[],count:1};
 }else{
  const p=w.p;
  if(at>p.first+3*H||close<p.edge-2*p.atr||close>p.edge+.5*p.atr){w.p=null;return}
  if(!p.armed||z[2]<p.edge-.1*p.atr){
   p.min=Math.min(p.min,close);if(close<=p.edge-.25*p.atr)p.armed=true;
   return;
  }
  p.depths.push((p.edge-p.min)/p.atr);
  p.last=at;p.min=close;p.armed=false;p.count++;
 }
 const {edge,atr,formed,first,depths,count}=w.p,age=(at-formed)/M,old=age>=120;
 const narrow=count>=3&&depths.at(-1)<depths.at(-2);
 const active=count>=2&&bullish(t)&&close>=edge-.25*atr&&close<=edge+.25*atr;
 if(!active||count!==2)return;
 const past=Array.from({length:20},(_,j)=>btc.v.get(t-(j+1)*5*M)[5]).sort((a,b)=>a-b);
 const med=(past[9]+past[10])/2,vol=btc.v.get(t)[5];
 const R=vol/med,P=(close-btc.m.get(t-M)[4])/atr;
 assert(med>0&&vol>0);
 let arms='E'+(R>=1?'J':'')+(P>=.25?'G':'')+(R>=1&&P>=.25?'C':'')+(R>=1?(P/R>=.25?'V':'W'):'');
 let buy=null;
 if(micro){
   const b=tape[at];arms='E';
   if(b){
    near(vol,b.buy+b.sell);buy=b.buy/vol;
    const weak=b.buy>b.sell&&P<.25,catching=b.buy<b.sell&&P>=0;
    arms+='O'+(weak?'A':'F')+(catching?'B':'')+(b.buy>b.sell&&P>=.25?'T':'')+(b.buy>=b.sell&&P>=0?'K':'');
   }
 }
 data.trials.push({...ctx,at:cn(at),first:cn(first),formed:cn(formed),age,count,edge,atr,close,vol,med,R,P,eff:P/R,buy,arms});
 const lows=Array.from({length:(at-first)/M},(_,j)=>btc.m.get(first+j*M)[3]);
 assert(lows.length>=10&&lows.length<=180);
 if(arms)return {at,time:at,tap:true,wave:true,edge,atr,close,ratio:null,arms,floorPrice:Math.min(...lows)};
}
function trial(g,lo,hi){
 refresh(lo,hi);cold=pool;refresh(Math.max(dt(label==="y23"?"2023-01-05":label==="y24"?"2024-01-01":"2022-10-30"),lo-32*DAY),hi);const roll=map(s=>[]);let box;
 const ctx={g,start:cn(lo),end:cn(hi)},accounts=runs.map(n=>build(n,ctx,lo,hi));
 let wave=null,w={},probe=null,tap=null,priorTap=-Infinity,plan,waiting={};const registry=new Map(),table=new Map(),regime=map(s=>({low:0,mid:0,high:0}));
 for(let t=lo;t<hi;t+=M){
  if(t%Q===0){box=boxes(t,lo,g,roll);plan=calculate(t,lo,waiting,ctx,registry,regime);table.set(t,plan.orig);}
  const maybe=plan.signal&&t%Q>=M&&t%Q<5*M;
  const rates=(funds.get(t)||[]).map(r=>({...r,t}));
  let quotes,candles;
  for(const st of accounts){
   const {d,e,v}=st;
   d.box=box;
   const testBox=d.rangeMode&&t%Q===(d.rangeMode==='D'?2:1)*M&&Object.keys(box).length;
   if(!testBox&&!maybe&&!d.chk&&!d.watch&&!d.probe&&!Object.keys(d.test).length&&!Object.keys(d.orders).length&&!Object.keys(d.deferred).length&&!Object.keys(d.positions).length&&!Object.keys(d.queue).length&&!rates.length){
    d.last=t;d.count++;continue;
   }
   if(!quotes){
    quotes=map(s=>({price:x[s].m.get(t)[1],trade:x[s].tick.get(t)[1],ts:t}));
    candles=map(s=>x[s].m.get(t-M));
   }
   const inds=plan.extras[d.tag]||plan.orig;
   if(Object.keys(d.orders).length)resolve(st,t,quotes,candles,inds);
   e.tick(d,{t,quotes,candles,inds,rules,rates});
   assert(!d.complete);
   const ps=Object.values(d.positions);
   if(ps.length){
    st.minutes++;if(ps.length===2)st.both++;
    st.lever=Math.max(st.lever,ps.reduce((a,p)=>a+Math.abs(p.q)*quotes[p.s].price,0)/d.eq);
   }

  }
 }
 for(const st of accounts){
 if(st.d.watch)st.d.logWatch(st.d.watch,hi,'到期');
 record(st,hi,table,registry);
}
 for(const s of pairs)data.regimes.push({...ctx,s,...regime[s]});
}


const start=dt('2022-10-30'),lo=dt('2022-12-01'),end=dt('2023-01-01');
for(const s of pairs){
 const r=read(new URL('./dec'+s.slice(0,3)+'.json',import.meta.url)),b=x[s];
 for(let t=start;t<end;t+=M){
  const n=(t-start)/M;assert(!b.m.has(t)&&!b.tick.has(t));
  b.m.set(t,[t,...r.m[n]]);b.tick.set(t,[t,...r.d[n]]);
  for(const step of [5*M,H])if((t+M)%step===0){
    const k=t+M-step,vals=Array.from({length:step/M},(_,i)=>b.m.get(k+i*M));
    const row=[k,vals[0][1],Math.max(...vals.map(o=>o[2])),Math.min(...vals.map(o=>o[3])),vals.at(-1)[4]];
    if(step===H)b.hour.set(k,row);
    else {b.five.set(k,row);b.v.set(k,[k,0,0,0,0,vals.reduce((n,o)=>n+b.tick.get(o[0])[5],0)]);}
  }
 }
 for(const [t,rate] of r.fund){
  if(t<=start)continue;
  if(!funds.has(t))funds.set(t,[]);
  assert(!funds.get(t).some(o=>o.s===s));
  funds.get(t).push({s,rate,price:b.m.get(t-M)[4]});b.f.push([t,rate]);
 }
}
for(const s of pairs)assert(funds.get(lo).some(v=>v.s===s)&&funds.get(end).some(v=>v.s===s));
trial('month',lo,end);
assert(!data.orders.length);
fs.writeFileSync(new URL('./risknov.json',import.meta.url),JSON.stringify({accounts:data.accounts,trades:data.trades}));
console.log('ok',data.accounts.length,data.trades.length);
