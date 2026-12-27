// Local history only. One independent cash ledger per experiment and time window.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {pricePlan,resolveSignal} from './reference/market.mjs';
import {M,H,Q,DAY,begin,until,x,pairs,cn,funds,lots,tiers,bars} from './lab/src/inputs.mjs';
import * as standard from './reference/study.mjs';
import * as stress from './A2/study.mjs';
const label=['august','sept','outside','hold','month'].find(k=>process.argv.includes('--'+k))||'main';
const dt=s=>Date.parse(s+'T00:00:00+08:00'),key=(s,t)=>s+'_'+cn(t),map=f=>Object.fromEntries(pairs.map(s=>[s,f(s)]));
const rules=map(s=>({...lots[s],minqty:lots[s].min,maxqty:lots[s].max,maxLever:+tiers[s].maxLever,unit:lots[s].step/lots[s].contractStep}));
console.log('RULES',rules);
const rounded=(p,tick,up)=>Number(((up?Math.ceil:Math.floor)(p/tick)*tick).toPrecision(13));
const pivot=(p,tick,d)=>Number(((d>0?Math.floor(p/tick+1e-8):Math.ceil(p/tick-1e-8))*tick).toPrecision(13));
const read=f=>JSON.parse(fs.readFileSync(f)),near=(a,b)=>assert(Math.abs(a-b)<1e-7,[a,b]);
const compare=false;
const prior=compare?read('ref/'+label+'-accounts.json'):[],old=compare?read('ref/'+label+'-orders.json'):[];
const data={accounts:[],trades:[],attempts:[],gates:[],matched:0,matchedTrades:0};
const intervals=[];
if(label==='month'){
 for(let j=0;j<23;j++){
  const u=i=>Date.UTC(2025,i,1)-8*H;
  intervals.push(['month',u(j),u(j+1)]);
 }
}else{
 const periods=label==='main'?[['dev',begin,dt('2026-01-01')],['check',dt('2026-01-01'),dt('2026-12-01')],['recent',dt('2026-12-01'),until]]:[[label,begin,until]];
 for(const [g,a,b] of periods)for(let t=a;t+15*DAY<=b;t+=15*DAY)intervals.push([g,t,t+15*DAY]);
}
const runs=['F','F2'];
// Auxiliary failed retest experiment. Original wait orders have setup===signal.
function calculate(t,lo,waiting,prev,ctx){
 const hr=map(s=>Array.from({length:100},(_,j)=>x[s].hour.get(Math.floor(t/H)*H-(100-j)*H)));
 const plans=map(s=>pricePlan(bars(x[s],t,Q,32),hr[s]));
 const orig=map(s=>{
   const peer=pairs.find(v=>s!==v);
   assert(hr[s].at(-1)[0]+H<=t&&plans[s].rows.at(-1)[0]+Q===t);
   const vol=plans[s].needed&&t>lo?Array.from({length:21},(_,j)=>{const u=t-(21-j)*Q;return [u,[0,5,10].reduce((a,k)=>a+x[s].v.get(u+k*M)[5],0)];}):null;
   return resolveSignal(s,plans[s],hr[s],vol,plans[peer].trend,waiting,t>lo);
 });
 const skip=map(s=>orig[s].type.B==='retest'?{...orig[s],code:{}}:orig[s]);
 const late=map(s=>{
  const i=orig[s],r=prev?.[s];
  if(r?.type.B!=='retest')return skip[s];
  assert(r.bar===t-Q&&i.bar===t);
  const d=r.code.B,edge=r.edges.B;
  const before=plans[s].rows.at(-2),level=before[d>0?2:3];
  assert(before[0]===t-2*Q&&before[4]===r.close);
  if(d*(i.close-edge)>0)return skip[s];
  const reason=i.code.B?'priority':d*i.trend>0?'opposite':'ready';
  data.gates.push({...ctx,s,k:key(s,t-Q),d:-d,setup:cn(r.start.B),retest:cn(t-Q),confirm:cn(t),originPrice:r.close,edge,level,confirmed:i.close,reason});
  if(reason!=='ready')return skip[s];
  return {...i,code:{B:-d},type:{B:'reverse'},edges:{B:edge},start:{B:r.bar},level};
 });
 return {orig,skip,late,signal:pairs.some(s=>orig[s].code.B||late[s].code.B)};
}
function build(n,ctx,lo,hi){
 const v=n[0],mult=n.endsWith('2')?2:1,e=mult===2?stress:standard,d=e.create(lo,hi-lo),id=ctx.g+'_'+ctx.start.slice(0,10)+'_'+n;
 const resting=new Map(),meta={...ctx,n,id},makerFee=(v==='C'?5:2)*mult/1e4;
 const obj={n,v,e,d,meta,resting,minutes:0,both:0,mtm:0,lever:0};
 return obj;
}
function record(st,hi){
 const {d,e,n,meta,v}=st;
 assert(!st.resting.size&&!d.complete&&d.count===(hi-d.start)/M);
 d.quotes=map(s=>({price:x[s].m.get(hi-M)[4],trade:x[s].tick.get(hi-M)[4],ts:hi}));
 for(const r of funds.get(hi)||[])e.settle(d,{...r,t:hi});
 e.finish(d,hi,label==='month'?'月末结算':'15 天到期');e.check(d);
 assert(d.closed===d.entries&&!d.gaps&&!d.fallback);
 const local=[];
 for(const z of d.ledger.filter(r=>r.net!==null)){
  const o=d.ledger.find(a=>a.net===null&&a.n===z.n);
  const passive=!!o.passive;
  assert(o.t>=o.signal+M&&o.margin<=.05*o.eqBefore+1e-7);
  const rv=o.setup===o.signal-Q;
  if(rv){
   assert(o.reason==='reverse'||(o.reason==='wait'&&o.s==='BTCUSDT'&&o.q<0));
   const g=data.gates.find(a=>a.s===o.s&&a.confirm===cn(o.signal)&&a.reason==='ready');
   assert(g&&Math.sign(o.q)===g.d&&g.d*(g.confirmed-g.edge)>=0);
  } else assert(o.reason!=='reverse'&&o.reason!=='retest');
  const k=key(o.s,rv?o.signal-Q:o.signal);
  if(z.reason==='主动止盈')assert(z.net>=o.goal-1e-7);
  const entryRaw=passive?o.fill:x[o.s].tick.get(o.t)[1],exitRaw=z.t===hi?x[o.s].tick.get(hi-M)[4]:x[o.s].tick.get(z.t)[1];
  const gross=o.q*(exitRaw-entryRaw),slip=gross-o.q*(z.fill-o.fill);
  const f=x[o.s].f.filter(([t])=>t>o.t&&t<=z.t).reduce((u,[t,r])=>u-o.q*r*x[o.s].m.get(t-M)[4],0);
  near(z.fund,f);near(z.net,gross-slip-z.fee-o.fee+z.fund);
  assert(z.t>o.t);
  local.push({...meta,k,s:o.s,d:Math.sign(o.q),q:o.q,setup:cn(o.setup),signal:cn(o.signal),entry:cn(o.t),exit:cn(z.t),type:rv?'reverse':o.reason,why:z.reason,entryPrice:o.fill,exitPrice:z.fill,entryRaw,exitRaw,stop:o.stop,take:o.take,goal:o.goal,eq:o.eqBefore,margin:o.margin,gross,slip,fee:o.fee+z.fee,fund:z.fund,net:z.net,fixed:5*z.net/o.margin,passive,forced:!!o.forced});
 }
 if(compare&&'ARY'.includes(v)){
  const {id}=meta;
  const a=prior.find(v=>v.id===id),prev=old.filter(r=>r.id===id);
  near(a.net,d.eq-100);near(a.dd,d.dd*100);assert.equal(prev.length,local.length);
  prev.forEach((r,i)=>{
   const z=local[i];
   for(const j of ['s','k','d','entry','exit','type','why'])assert.equal(r[j],z[j]);
   for(const j of ['entryPrice','exitPrice','net','slip','fund','fee','margin'])near(r[j],z[j]);
   data.matchedTrades++;
  });
  data.matched++;
 }
 const ret=local.filter(z=>z.type==='reverse'),sum=(a,k)=>a.reduce((b,z)=>b+z[k],0);
 near(sum(local,'net'),d.eq-100);
 data.accounts.push({...meta,count:d.entries,win:d.wins,net:d.eq-100,eq:d.eq,dd:d.dd*100,low:d.low,fee:d.fees,slip:sum(local,'slip'),fund:d.funding,reb:d.eq+.65*d.fees,tp:local.filter(z=>z.why==='主动止盈').length,retest:ret.length,rwin:ret.filter(z=>z.net>0).length,rnet:sum(ret,'net'),rfee:sum(ret,'fee'),rslip:sum(ret,'slip'),rfund:sum(ret,'fund'),held:st.minutes,dual:st.both,samples:d.count,maxLev:st.lever});
 data.trades.push(...local);
}
function trial(g,lo,hi){
 const ctx={g,start:cn(lo),end:cn(hi)},accounts=runs.map(n=>build(n,ctx,lo,hi));
 let plan,waiting={};
 for(let t=lo;t<hi;t+=M){
  if(t%Q===0)plan=calculate(t,lo,waiting,plan?.orig,ctx);
  const maybe=plan.signal&&t%Q>=M&&t%Q<5*M;
  const rates=(funds.get(t)||[]).map(r=>({...r,t}));
  let quotes,candles;
  for(const st of accounts){
   const {d,e,v,resting}=st;
   if(!maybe&&!resting.size&&!Object.keys(d.positions).length&&!Object.keys(d.queue).length&&!rates.length){
    d.last=t;d.count++;continue;
   }
   if(!quotes){
    quotes=map(s=>({price:x[s].m.get(t)[1],trade:x[s].tick.get(t)[1],ts:t}));
    candles=map(s=>x[s].m.get(t-M));
   }
   const inds=!maybe||v==='A'?plan.orig:v==='R'?plan.skip:plan.late;
   e.tick(d,{t,quotes,candles,inds,rules,rates});
   assert(!d.complete);
   const ps=Object.values(d.positions);
   if(ps.length){
    st.minutes++;if(ps.length===2)st.both++;
    st.lever=Math.max(st.lever,ps.reduce((a,p)=>a+Math.abs(p.q)*quotes[p.s].price,0)/d.eq);
   }

  }
 }
 for(const st of accounts)record(st,hi);
}
for(const batch of intervals)trial(...batch);
assert(data.attempts.every(a=>a.status!=='resting'));
if(compare)assert(data.matched===prior.length&&data.matchedTrades===old.length);
const raw=JSON.stringify(data),path='out/reverse-'+label+'.json';
if(!fs.existsSync(path)&&process.argv.includes('--save'))fs.writeFileSync(path,raw,{flag:'wx'});
assert(fs.readFileSync(path,'utf8')===raw);
console.log('PASS',label,intervals.length,'periods',data.accounts.length,'accounts',data.trades.length,'trades',data.attempts.length,'requests',data.matched,'prior runs',data.matchedTrades,'matched orders');
