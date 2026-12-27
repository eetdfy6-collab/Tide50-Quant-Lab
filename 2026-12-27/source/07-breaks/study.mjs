// Local history only. One independent cash ledger per experiment and time window.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {pricePlan,resolveSignal} from './reference/market.mjs';
import {M,H,Q,DAY,begin,until,x,pairs,cn,funds,lots,tiers,bars} from './lab/src/inputs.mjs';
import * as standard from './reference/analysis.mjs';
import * as stress from './A2/analysis.mjs';
const label=['july','august','sept','outside','hold','month'].find(k=>process.argv.includes('--'+k))||'main';
const dt=s=>Date.parse(s+'T00:00:00+08:00'),key=(s,t)=>s+'_'+cn(t),map=f=>Object.fromEntries(pairs.map(s=>[s,f(s)]));
const rules=map(s=>({...lots[s],minqty:lots[s].min,maxqty:lots[s].max,maxLever:+tiers[s].maxLever,unit:lots[s].step/lots[s].contractStep}));

const rounded=(p,tick,up)=>Number(((up?Math.ceil:Math.floor)(p/tick)*tick).toPrecision(13));
const read=f=>JSON.parse(fs.readFileSync(f)),near=(a,b)=>assert(Math.abs(a-b)<1e-7,[a,b]);
const compare=label!=='july';
const prior=compare?read('ref/'+label+'.json'):{accounts:[],trades:[]};
const data={accounts:[],trades:[],gates:[],regimes:[],matched:0,matchedTrades:0};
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
const runs=['A','E','W','T','N','H'].flatMap(n=>[n,n+'2']);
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
  if(t>lo)regime[s][group]++;
  if(!direct(s,i))continue;
  const r=plans[s].rows,last=r.at(-1),b=r.slice(-21,-1),edge=d>0?Math.max(...b.map(p=>p[2])):Math.min(...b.map(p=>p[3]));
  const atr=r.slice(-14).reduce((n,p,j)=>n+Math.max(p[2],r[j+17][4])-Math.min(p[3],r[j+17][4]),0)/14;
  near(edge,i.edges.B);near(atr,i.atr);
  assert(i.er>=.3&&i.v>=3&&i.trend===d&&d*(i.close-edge)>=.25*atr&&a>=.0025&&a<=.015&&t===i.bar);
  const k=key(s,t),item={...ctx,k,s,d,signal:cn(t),C:i.close,A:i.atr,atrPct:100*a,band:group,edge,advance:d*(i.close-edge)/i.atr,previous:d*(i.close-r.at(-5)[4])/i.atr,range:(last[2]-last[3])/i.atr,er:i.er,ratio:i.v};
  assert(!registry.has(k));registry.set(k,item);data.gates.push(item);
 }
 return {orig,signal:pairs.some(s=>orig[s].code.B)};
}
function select(v,orig,quotes){
 if(v==='A'||v==='T')return orig;
 return map(s=>{
   const i=orig[s];
   if(!direct(s,i))return i;
   const d=i.code.B;
   const pass=v==='E'?d*(i.close-i.edges.B)<=i.atr:v==='W'?d*(quotes[s].price-i.close)<=0:v==='H'?i.atr/i.close>=.01:false;
   return pass?i:{...i,code:{}};
 });
}
function build(n,ctx,lo,hi){
 const v=n[0],e=n.endsWith('2')?stress:standard,d=e.create(lo,hi-lo),id=ctx.g+'_'+ctx.start.slice(0,10)+'_'+n;
 d.noTrail=v==='T';
 return {n,v,e,d,meta:{...ctx,n,id},minutes:0,both:0,lever:0};
}
// Isolated exit audit. Replay a fixed fill twice, without feeding results into any decisions.
function shadow(o,table,end,trail){
 const s=o.s,dir=Math.sign(o.q),qty=o.q,side=dir>0?3:2,a=x[s],tick=rules[s].tick;
 const sig=table.get(o.signal)[s],dist=Math.min(.02,Math.max(.008,2*sig.atr/sig.close));
 let stop=o.stop,changed=0,funding=0;
 for(let t=o.t+M;t<=end;t+=M){
  for(const f of funds.get(t)||[])if(f.s===s)funding-=f.rate*f.price*qty;
  const price=t===end?a.tick.get(t-M)[4]:a.tick.get(t)[1],fill=price*(1-dir*.0006);
  const net=qty*(fill-o.fill)-Math.abs(qty)*fill*.0005-o.fee+funding;
  let why=null;
  if(t===end)why=label==='month'?'月末结算':'15 天到期';
  else {
   const prev=a.m.get(t-M),mark=a.m.get(t)[1],i=table.get(t-t%Q)[s];
   const hit=dir*(prev[side]-stop)<=0;
   const trigger=dir>0?mark:i.bar>o.t?i.close:null;
   if(trail&&!hit&&!changed&&trigger!=null&&dir*(trigger/o.fill-1)>=dist){
    stop=rounded(o.fill*(1+dir*.0025),tick,dir>0);changed=t;
   }
   if(hit||dir*(mark-stop)<=0)why=changed?'移动保护':'止损';
   else if(dir*(mark-o.take)>=0&&net>=o.goal)why='主动止盈';
   else if(i.bar>o.t&&i.trend*dir<0)why='小时区间反向';
   else if(t-o.t>=12*H)why='持仓超时';
  }
  if(why)return {net,why,t,changed};
 }
 throw Error('no shadow exit');
}
function diagnose(o,z,g,table,end){
 const t=o.t,s=o.s,a=x[s],d=g.d,C=g.C,A=g.A,raw=a.tick.get(t)[1],mark=a.m.get(t)[1];
 const orig=shadow(o,table,end,true),alt=shadow(o,table,end,false);
 near(orig.net,z.net);assert(orig.t===z.t&&orig.why===z.reason);
 const v={...g,lag:(t-o.signal)/M,decisionMark:mark,waitATR:d*(mark-C)/A,basisATR:d*(raw-mark)/A,waitBP:1e4*d*(mark/C-1),entryATR:d*(o.fill-C)/A,slipATR:d*(o.fill-raw)/A,hold:(z.t-t)/M,armed:orig.changed?cn(orig.changed):null,noTrail:alt.net,altExit:cn(alt.t),altWhy:alt.why};
 assert(v.lag>=1&&v.lag<5&&v.waitATR<=.5+1e-8&&d*(mark-g.edge)>0);
 near(v.entryATR,v.waitATR+v.basisATR+v.slipATR);
 for(const k of [15,60,240]){
  if(t+k*M>end)continue;
  const e=t+k*M,last=e===end?a.tick.get(e-M)[4]:a.tick.get(e)[1];
  const q=d*500/(raw*(1+d*.0006)),out=last*(1-d*.0006);
  let fund=0,best=raw,worst=raw;
  for(let u=t;u<e;u+=M){
   const bar=a.tick.get(u);
   const h=bar[d>0?2:3],l=bar[d>0?3:2];
   if(d*(h-best)>0)best=h;
   if(d*(l-worst)<0)worst=l;
   for(const ft of funds.get(u+M)||[])if(ft.s===s)fund-=q*ft.rate*ft.price;
  }
  v['raw'+k]=1e4*d*(last/raw-1);
  v['net'+k]=(q*(out-raw*(1+d*.0006))-(500+Math.abs(q)*out)*.0005+fund)*20;
  v['mfe'+k]=1e4*d*(best/raw-1);v['mae'+k]=1e4*d*(worst/raw-1);
 }
 if(o.signal+4*Q<=end){
  v.lost=0;v.nextReturn=1e4*d*(a.m.get(o.signal+Q-M)[4]/mark-1);
  for(let j=1;j<=4;j++)if(d*(a.m.get(o.signal+j*Q-M)[4]-g.edge)<=0){v.lost=j;break}
 }
 return v;
}
function record(st,hi,table,registry){
 const {d,e,n,meta,v}=st;
 assert(!d.complete&&d.count===(hi-d.start)/M);
 d.quotes=map(s=>({price:x[s].m.get(hi-M)[4],trade:x[s].tick.get(hi-M)[4],ts:hi}));
 for(const r of funds.get(hi)||[])e.settle(d,{...r,t:hi});
 e.finish(d,hi,label==='month'?'月末结算':'15 天到期');e.check(d);
 assert(d.closed===d.entries&&!d.gaps&&!d.fallback);
 const local=[];
 for(const z of d.ledger.filter(r=>r.net!==null)){
  const o=d.ledger.find(a=>a.net===null&&a.n===z.n);
  
  assert(o.t>=o.signal+M&&o.margin<=.05*o.eqBefore+1e-7);
  const k=key(o.s,o.signal);
  if(z.reason==='主动止盈')assert(z.net>=o.goal-1e-7);
  const entryRaw=x[o.s].tick.get(o.t)[1],exitRaw=z.t===hi?x[o.s].tick.get(hi-M)[4]:x[o.s].tick.get(z.t)[1];
  const gross=o.q*(exitRaw-entryRaw),slip=gross-o.q*(z.fill-o.fill);
  const f=x[o.s].f.filter(([t])=>t>o.t&&t<=z.t).reduce((u,[t,r])=>u-o.q*r*x[o.s].m.get(t-M)[4],0);
  near(z.fund,f);near(z.net,gross-slip-z.fee-o.fee+z.fund);
  assert(z.t>o.t);
  const fact=registry.get(k);
  if(o.reason==='fast'){
   assert(fact&&v!=='N');
   if(v==='E')assert(fact.advance<=1);
   if(v==='H')assert(fact.band==='high');
   if(v==='W')assert(fact.d*(x[o.s].m.get(o.t)[1]-fact.C)<=0);
  }
  const extra=n==='A'&&o.reason==='fast'?diagnose(o,z,fact,table,hi):{};
  local.push({...meta,...extra,k,s:o.s,d:Math.sign(o.q),q:o.q,setup:cn(o.setup),signal:cn(o.signal),entry:cn(o.t),exit:cn(z.t),type:o.reason,why:z.reason,entryPrice:o.fill,exitPrice:z.fill,entryRaw,exitRaw,stop:o.stop,take:o.take,goal:o.goal,eq:o.eqBefore,margin:o.margin,gross,slip,fee:o.fee+z.fee,fund:z.fund,net:z.net,fixed:5*z.net/o.margin});
 }
 if(compare&&v==='A'){
  const {id}=meta;
  const a=prior.accounts.find(v=>v.id===id),prev=prior.trades.filter(r=>r.id===id);
  near(a.net,d.eq-100);near(a.dd,d.dd*100);assert.equal(prev.length,local.length);
  prev.forEach((r,i)=>{
   const z=local[i];
   for(const j of ['s','k','d','entry','exit','type','why'])assert.equal(r[j],z[j]);
   for(const j of ['entryPrice','exitPrice','net','slip','fund','fee','margin'])near(r[j],z[j]);
   data.matchedTrades++;
  });
  data.matched++;
 }
 const ret=local.filter(z=>z.type==='fast'),sum=(a,k)=>a.reduce((b,z)=>b+z[k],0);
 near(sum(local,'net'),d.eq-100);
 data.accounts.push({...meta,count:d.entries,win:d.wins,net:d.eq-100,eq:d.eq,dd:d.dd*100,low:d.low,fee:d.fees,slip:sum(local,'slip'),fund:d.funding,reb:d.eq+.65*d.fees,tp:local.filter(z=>z.why==='主动止盈').length,fast:ret.length,fastWins:ret.filter(z=>z.net>0).length,fastNet:sum(ret,'net'),fastFee:sum(ret,'fee'),fastSlip:sum(ret,'slip'),fastFund:sum(ret,'fund'),held:st.minutes,dual:st.both,samples:d.count,maxLev:st.lever});
 data.trades.push(...local);
}
function trial(g,lo,hi){
 const ctx={g,start:cn(lo),end:cn(hi)},accounts=runs.map(n=>build(n,ctx,lo,hi));
 let plan,waiting={};const registry=new Map(),table=new Map(),regime=map(s=>({low:0,mid:0,high:0}));
 for(let t=lo;t<hi;t+=M){
  if(t%Q===0){plan=calculate(t,lo,waiting,ctx,registry,regime);table.set(t,plan.orig);}
  const maybe=plan.signal&&t%Q>=M&&t%Q<5*M;
  const rates=(funds.get(t)||[]).map(r=>({...r,t}));
  let quotes,candles;
  for(const st of accounts){
   const {d,e,v}=st;
   if(!maybe&&!Object.keys(d.positions).length&&!Object.keys(d.queue).length&&!rates.length){
    d.last=t;d.count++;continue;
   }
   if(!quotes){
    quotes=map(s=>({price:x[s].m.get(t)[1],trade:x[s].tick.get(t)[1],ts:t}));
    candles=map(s=>x[s].m.get(t-M));
   }
   const inds=maybe?select(v,plan.orig,quotes):plan.orig;
   e.tick(d,{t,quotes,candles,inds,rules,rates});
   assert(!d.complete);
   const ps=Object.values(d.positions);
   if(ps.length){
    st.minutes++;if(ps.length===2)st.both++;
    st.lever=Math.max(st.lever,ps.reduce((a,p)=>a+Math.abs(p.q)*quotes[p.s].price,0)/d.eq);
   }

  }
 }
 for(const st of accounts)record(st,hi,table,registry);
 for(const s of pairs)data.regimes.push({...ctx,s,...regime[s]});
}
for(const batch of intervals)trial(...batch);

if(compare)assert(data.matched===prior.accounts.length&&data.matchedTrades===prior.trades.length);
const raw=JSON.stringify(data),path='runs/'+label+'.json';
if(!fs.existsSync(path)&&process.argv.includes('--save'))fs.writeFileSync(path,raw,{flag:'wx'});
assert(fs.readFileSync(path,'utf8')===raw);
console.log('PASS',label,intervals.length,'periods',data.accounts.length,'accounts',data.trades.length,'trades',data.gates.length,'direct fast signals',data.matched,'prior runs',data.matchedTrades,'matched orders');
