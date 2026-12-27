import fs from 'node:fs';
import assert from 'node:assert/strict';
import {pricePlan,resolveSignal} from './reference/market.mjs';
import {M,H,Q,DAY,begin,until,x,pairs,cn,funds,lots,tiers,bars} from './lab/src/inputs.mjs';
import * as standard from './reference/engine.mjs';
import * as stress from './A2/engine.mjs';
const map=f=>Object.fromEntries(pairs.map(s=>[s,f(s)]));
const rules=map(s=>({...lots[s],minqty:lots[s].min,maxqty:lots[s].max,maxLever:+tiers[s].maxLever}));
const dt=s=>Date.parse(s+'T00:00:00+08:00'),day=24*H;
const label=process.argv.includes('--sept')?'sept':process.argv.includes('--outside')?'outside':process.argv.includes('--hold')?'hold':'main';
const read=f=>JSON.parse(fs.readFileSync(f));
const prior=label==='sept'?[]:[read('ref/'+label+'.json'),read('ref/'+label+'-retest.json')];
const baseline=prior.flatMap(a=>a.records);
const key=(s,t)=>s+'_'+cn(t),previous=new Map(baseline.filter(z=>z.n==='A'&&z.g==='dev'&&z.reason==='retest').map(z=>[z.s+'_'+z.signal,z.net*5/z.margin]));
const near=(a,b)=>assert(Math.abs(a-b)<1e-7,[a,b]);
const output=(name,obj)=>{
 const f='out/'+name+'.json',raw=JSON.stringify(obj);
 if(!fs.existsSync(f)&&process.argv.includes('--save'))fs.writeFileSync(f,raw,{flag:'wx'});
 assert(fs.readFileSync(f,'utf8')===raw,f);
};
const dim=11;
function fit(a){
 const sum=v=>v.reduce((s,z)=>s+z,0),avg=v=>sum(v)/v.length,range=Array.from({length:dim},(_,j)=>j);
 const mean=range.map(i=>avg(a.map(z=>z.vec[i]))),sd=range.map(i=>Math.sqrt(avg(a.map(z=>(z.vec[i]-mean[i])**2)))||1);
 const inputs=a.map(z=>vector(z.vec,{mean,sd})),n=a.length;
 const matrix=Array.from({length:dim+1},(_,i)=>[...Array.from({length:dim+1},(_,j)=>avg(inputs.map(r=>r[i]*r[j]))+(i===j&&i!==0?.1:0)),avg(inputs.map((r,j)=>r[i]*a[j].y))]);
 for(let i=0;i<=dim;i++){
  const t=matrix[i][i];assert(t>1e-9);
  matrix[i]=matrix[i].map(v=>v/t);
  for(let j=0;j<=dim;j++)if(j!==i){
    const k=matrix[j][i];matrix[j]=matrix[j].map((v,b)=>v-k*matrix[i][b]);
  }
 }
 return {n,mean,sd,w:matrix.map(r=>r.at(-1))};
}
function vector(v,mod){return [1,...v.map((t,i)=>Math.max(-3,Math.min(3,(t-mod.mean[i])/mod.sd[i])))];}
const full=[],features=[],byKey=new Map(),results=[],trades=[],outcomes=[];
const intervals=label==='main'?[['dev',begin,dt('2026-01-01')],['check',dt('2026-01-01'),dt('2026-12-01')],['recent',dt('2026-12-01'),until]]:[[label,begin,until]];
const timetable=new Map();
function extract(g,lo,hi){
 let waiting={},history=new Map();
 for(let t=lo;t<hi;t+=Q){
   const hr=map(s=>Array.from({length:100},(_,j)=>x[s].hour.get(Math.floor(t/H)*H-(100-j)*H)));
   const plans=map(s=>pricePlan(bars(x[s],t,Q,32),hr[s]));
   const vs=map(s=>Array.from({length:21},(_,j)=>{const u=t-(21-j)*Q;return [u,[0,5,10].reduce((a,k)=>a+x[s].v.get(u+k*M)[5],0)]}));
   const before={...waiting};
   const inds=map(s=>{
    const peer=pairs.find(v=>s!==v);
    assert(hr[s].at(-1)[0]+H<=t&&plans[s].rows.at(-1)[0]+Q===t&&vs[s].at(-1)[0]+Q===t);
    return resolveSignal(s,plans[s],hr[s],plans[s].needed&&t>lo?vs[s]:null,plans[peer].trend,waiting,t>lo);
   });
   timetable.set(t,inds);
   for(const s of pairs){
    const i=inds[s],peer=pairs.find(a=>a!==s),r=plans[s].rows.at(-1),v1=vs[s].at(-1)[1];
    if(waiting[s]?.time===t){
      const j=resolveSignal(s,plans[s],hr[s],vs[s],plans[peer].trend,{},true);
      assert(j.er<.30&&v1>0&&j.v>0);
      // Identify the source signal using the same explicit breakout gate as the deployed copy.
      history.set(key(s,t),{er:j.er,v:v1,atr:i.atr,close:i.close,trend:i.trend,volRatio:j.v,dir:waiting[s].dir,edge:waiting[s].edge});
    }
    if(i.type.B!=='retest')continue;
    const w=before[s],d=i.code.B,a=history.get(key(s,i.start.B)),E=i.edges.B,A=a.atr;
    assert(w&&w.atr===A&&a.dir===d&&a.edge===E&&w.time===i.start.B&&w.time<t&&t-w.time<=4*Q);
    assert(!(s==='BTCUSDT'&&d<0));
    const last=plans[peer].rows.at(-1),u=d*(r[d>0?3:2]-E)/A,b=d*(i.close-E)/A,h=r[2]===r[3]?.5:d>0?(i.close-r[3])/(r[2]-r[3]):(r[2]-i.close)/(r[2]-r[3]);
    const v=v1/a.v,p=Math.sign(d*(last[4]-last[1])),age=(t-w.time)/Q;
    const minuteClose=Array.from({length:15},(_,j)=>x[s].m.get(t-(15-j)*M)[4]);
    const k=minuteClose.filter(c=>d*(c-E)>0).length;
    assert(u<=.2500001&&b>0&&k>0&&k<=15&&age>=1&&age<=4);
    const z={key:key(s,t),g,lo:cn(lo),s,d,t,signal:cn(t),origin:cn(w.time),originMs:w.time,er:a.er,currentEr:i.er,A,E,originClose:a.close,originVolume:a.v,originVolRatio:a.volRatio,vol:v1,liveVolume:i.v!==null&&i.v!==undefined,open:r[1],high:r[2],low:r[3],C:i.close,u,b,h,k,v,p,age,minuteClose};
    z.accept={A:true,R:false,H:u>=-.25&&h>=2/3&&b>=.25,V:v<1,D:k>=10,J:p>0,C:k>=10&&h>=2/3};
    z.accept.U=z.accept.H&&z.accept.V;
    features.push(z);byKey.set(z.key,z);
    // Outcomes go in a separate table and cannot reach entry filters.
    const out={key:z.key};
    for(const q of [2,4,8]){
      const count=q*15;let tag='open',at=null;
      if(t+q*Q>hi)tag='missing';
      else for(let n=1;n<=q;n++){
       const bar=x[s].m.get(t+n*Q-M);assert(bar[0]+M>t);
       if(d*(bar[4]-i.close)>=A)tag='follow';
       else if(d*(bar[4]-E)<=0)tag='lost';
       if(tag!=='open'){at=n*15;break}
      }
      out['tag'+count]=tag;out['minutes'+count]=at;
    }
    outcomes.push(out);
   }
 }
}
for(const [g,lo,hi] of intervals)for(let t=lo;t+15*day<=hi;t+=15*day){extract(g,t,t+15*day);full.push([g,t,t+15*day])}
assert(features.length===byKey.size);
const {derive}=await import('./reference/candidate.mjs');
for(const z of features){
 const s=z.s,t=z.originMs,bx=bars(x[s],t,Q,32),hr=Array.from({length:100},(_,j)=>x[s].hour.get(Math.floor(t/H)*H-(100-j)*H));
 const v=Array.from({length:21},(_,j)=>{const u=t-(21-j)*Q;return [u,[0,5,10].reduce((a,k)=>a+x[s].v.get(u+k*M)[5],0)]});
 const root=derive(bx,hr,v);
 assert(!root.side||root.entryType==='breakout');z.source=root.side?'breakout':'fast';
 z.vec=[z.u,z.b,z.h,Math.log1p(z.v),z.k/15,z.p,z.age,z.er,+(z.source==='fast'),+(s==='ETHUSDT'),z.d];
 assert(z.vec.length===dim&&z.vec.every(Number.isFinite));
}
if(label==='main'){
 const train=features.filter(z=>z.g==='dev'&&previous.has(z.key)).map(z=>({vec:z.vec,y:previous.get(z.key)}));
 assert.equal(train.length,121);output('model',fit(train));
}
const model=read('out/model.json');
for(const z of features){
 z.score=vector(z.vec,model).reduce((a,b,j)=>a+b*model.w[j],0);
 z.accept.M=z.score>0;
}
output(label+'-features',features);output(label+'-labels',outcomes);
console.log('PASS frozen',label,features.length,'candidates',full.length,'periods');
const names=['W','Y'];
const allow=new Map(),tracking=[];
for(const z of features){
 const arrival=z.t+Q;
 const cur=timetable.get(arrival)?.[z.s];
 if(!cur||cn(arrival)===cn(Date.parse(z.lo.replace(' ','T')+':00+08:00')+15*day))continue;
 assert(cur.bar===arrival);
 const d=z.d,accept=cur.code.B?'other':d*cur.trend<0?'against':d*(cur.close-z.E)<=0?'lost':d*(cur.close-z.C)<=0?'stalled':'ok';
 const high=d*(cur.close-(d>0?z.high:z.low))>0;
 tracking.push({k:z.key,arrival:cn(arrival),original:z.C,newRef:cur.close,age:z.age,accept,high,moveBP:1e4*d*(cur.close/z.C-1)});
 if(accept!=='ok')continue;
 const next={...cur,code:{B:d},type:{B:'retest'},edges:{B:z.E},start:{B:z.originMs}};
 allow.set(key(z.s,arrival),{next,high});
}
output(label+'-gate',tracking);
const runs=names.flatMap(n=>[n,n+'2']);
let nmatch=0,matches=0;
function trial(g,lo,hi){
 const accounts=Object.fromEntries(runs.map(n=>[n,standard.create(lo)]));
 for(const n of runs)if(n.endsWith('2'))accounts[n]=stress.create(lo);
 let inds;
 for(let t=lo;t<hi;t+=M){
  if(t%Q===0)inds=timetable.get(t);
  const lastQ=Math.floor(t/Q)*Q,quotes=map(s=>({price:x[s].m.get(t)[1],trade:x[s].tick.get(t)[1],ts:t})),candles=map(s=>x[s].m.get(t-M));
  const rates=(funds.get(t)||[]).map(r=>({...r,t}));
  const maybe=t-lastQ>=M&&t-lastQ<5*M&&pairs.some(s=>inds[s].code.B||allow.has(key(s,lastQ)));
  for(const n of runs){
   const d=accounts[n];if(d.complete)continue;
   const e=n.endsWith('2')?stress:standard;
   // Empty minutes have no holdings, no queued offer, no new entry and no funding impact.
   if(!maybe&&!Object.keys(d.positions).length&&!Object.keys(d.queue).length&&!rates.length){
    d.last=t;d.count++;d.quotes=quotes;continue;
   }
   const sel=maybe?map(s=>{
    const i=inds[s];
    const late=allow.get(key(s,lastQ));
    if(late&&(n[0]==='W'||late.high)){
     assert(!i.code.B&&t>=late.next.bar+M);
     return late.next;
    }
    if(i.type.B!=='retest')return i;
    return {...i,code:{}};
   }):inds;
   e.tick(d,{t,quotes,candles,inds:sel,rules,rates});
  }
 }
 for(const n of runs){
  const e=n.endsWith('2')?stress:standard,d=accounts[n],id=g+'_'+cn(lo).slice(0,10)+'_'+n;
  assert(!d.complete&&d.count===21600);
  d.quotes=map(s=>({price:x[s].m.get(hi-M)[4],trade:x[s].tick.get(hi-M)[4],ts:hi}));
  for(const ft of funds.get(hi)||[])e.settle(d,{...ft,t:hi});
  e.finish(d,hi,'15 天到期');e.check(d);
  assert(d.closed===d.entries&&!d.gaps&&!d.fallback);
  const local=[];
  for(const z of d.ledger.filter(r=>r.net!==null)){
   const o=d.ledger.find(a=>a.net===null&&a.n===z.n);
   assert(o.t>=o.signal+M&&o.margin<=.05*o.eqBefore+1e-7);
   const k=key(o.s,o.reason==='retest'?o.signal-Q:o.signal);
   if(o.reason==='retest'){
    const z=byKey.get(k);assert(z.originMs===o.setup&&o.t>=z.t+Q+M);
    const current=x[z.s].m.get(o.signal-M)[4];
    assert(z.d*(current-z.C)>0&&z.d*(current-z.E)>0);
    if(n[0]==='Y')assert(z.d*(current-(z.d>0?z.high:z.low))>0);
   }
   if(z.reason==='主动止盈')assert(z.net>=o.goal-1e-7);
   const entryRaw=x[o.s].tick.get(o.t)[1],exitRaw=z.t===hi?x[o.s].tick.get(hi-M)[4]:x[o.s].tick.get(z.t)[1];
   const gross=o.q*(exitRaw-entryRaw),slip=gross-o.q*(z.fill-o.fill);
   near(z.net,gross-slip-z.fee-o.fee+z.fund);
   local.push({id,g,n,k,s:o.s,d:Math.sign(o.q),q:o.q,setup:cn(o.setup),signal:cn(o.signal),entry:cn(o.t),exit:cn(z.t),type:o.reason,why:z.reason,entryPrice:o.fill,exitPrice:z.fill,entryRaw,exitRaw,stop:o.stop,take:o.take,goal:o.goal,eq:o.eqBefore,margin:o.margin,gross,slip,fee:o.fee+z.fee,fund:z.fund,net:z.net,fixed:5*z.net/o.margin});
  }
  if(prior.length&&'AR'.includes(n[0])){
   const a=prior[n[0]==='R'?1:0].out.find(v=>v.id===id),old=baseline.filter(r=>r.id===id);
   near(a.net,d.eq-100);near(a.dd,d.dd*100);assert.equal(old.length,local.length);
   old.forEach((r,i)=>{const z=local[i];assert(r.s===z.s&&r.reason===z.type&&r.entry===z.entry&&r.exit===z.exit&&r.why===z.why);near(r.net,z.net);matches++});nmatch++;
  }
  const ret=local.filter(z=>z.type==='retest');
  results.push({id,n,g,start:cn(lo),end:cn(hi),count:d.entries,win:d.wins,net:d.eq-100,eq:d.eq,dd:d.dd*100,low:d.low,fee:d.fees,slip:local.reduce((a,z)=>a+z.slip,0),fund:d.funding,reb:d.eq+.65*d.fees,tp:local.filter(z=>z.why==='主动止盈').length,retest:ret.length,rwin:ret.filter(z=>z.net>0).length,rnet:ret.reduce((a,z)=>a+z.net,0)});
  trades.push(...local);
 }
}
for(const batch of full)trial(...batch);
output(label+'-later-orders',trades);output(label+'-later-accounts',results);
console.log('PASS replay',label,results.length,'accounts',trades.length,'trades',nmatch,'prior runs',matches,'matched orders');
