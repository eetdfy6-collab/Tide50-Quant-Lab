import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath,pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
import {pricePlan,resolveSignal} from '../../02-cloud/reference/market.mjs';
const base=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../../02-cloud');
const trend=path.resolve(process.env.TREND_HOME||path.join(base,'../01-trend'));
process.chdir(trend);
const {M,H,Q,DAY,begin,until,x,pairs,cn,funds,lots,tiers,bars}=await import(pathToFileURL(path.join(trend,'lab/src/inputs.mjs')));
const extra=process.argv.includes('--retest');
const variants=extra?['R','F','T','R2','F2','T2']:['A','B','A2','B2'],engine={};
for(const n of variants)engine[n]=await import('../../02-cloud/'+(extra?(n.endsWith('2')?'A2':'A'):n)+'/engine.mjs');
const map=f=>Object.fromEntries(pairs.map(s=>[s,f(s)]));
const rules=map(s=>({...lots[s],minqty:lots[s].min,maxqty:lots[s].max,maxLever:+tiers[s].maxLever}));
const out=[],records=[],checks=[];
const dt=s=>Date.parse(s+'T00:00:00+08:00'),day=24*H;
const label=process.argv.includes('--outside')?'outside':process.argv.includes('--hold')?'hold':'main';
function run(g,lo,hi,probe=false){
 const accounts=Object.fromEntries(variants.map(n=>[n,engine[n].create(lo)]));
 let waiting={},inds={};
 for(let t=lo;t<hi;t+=M){
  if(t%Q===0){
   const hr=map(s=>Array.from({length:100},(_,j)=>x[s].hour.get(Math.floor(t/H)*H-(100-j)*H)));
   const plans=map(s=>pricePlan(bars(x[s],t,Q,32),hr[s]));
   inds=map(s=>{
    const peer=pairs.find(v=>s!==v),v=Array.from({length:21},(_,j)=>{const u=t-(21-j)*Q;return [u,[0,5,10].reduce((a,k)=>a+x[s].v.get(u+k*M)[5],0)]});
    assert(hr[s].at(-1)[0]+H<=t&&plans[s].rows.at(-1)[0]+Q===t&&v.at(-1)[0]+Q===t);
    return resolveSignal(s,plans[s],hr[s],plans[s].needed&&t>lo?v:null,plans[peer].trend,waiting,t>lo);
   });
   if(probe&&t===dt('2026-12-26')+18*H){
    const i=inds.BTCUSDT;
    checks.push({g,...i,level:i.close*1.008});assert(i.code.B===-1);
   }
  }
  const quotes=map(s=>({price:x[s].m.get(t)[1],trade:x[s].tick.get(t)[1],ts:t})),candles=map(s=>x[s].m.get(t-M));
  for(const n of variants){
   const d=accounts[n];if(d.complete)continue;
   const v=engine[n];
   const selected=extra?map(s=>{
    const i=inds[s],d=i.code.B,k=i.type.B;
    if(!d||s==='BTCUSDT'&&d<0||k!=='retest'&&n[0]!=='T')return i;
    assert(candles[s][0]+M===t);
    if(n[0]==='R'||d*(candles[s][4]-candles[s][1])<=0)return {...i,code:{}};
    return i;
   }):inds;
   v.tick(d,{t,quotes,candles,inds:selected,rules,rates:(funds.get(t)||[]).map(r=>({...r,t}))});
   if(t%day===0)v.check(d);
  }
 }
 for(const n of variants){
  const v=engine[n],d=accounts[n],cutoff=hi;
  if(!d.complete){
   d.quotes=map(s=>({price:x[s].m.get(cutoff-M)[4],trade:x[s].tick.get(cutoff-M)[4],ts:cutoff}));
   for(const ft of funds.get(cutoff)||[])v.settle(d,{...ft,t:cutoff});
   v.finish(d,cutoff,probe?'探针结束计价':'15 天到期');
  }
  v.check(d);assert(d.entries===d.closed&&!d.gaps&&!d.fallback);
  const closed=d.ledger.filter(a=>a.net!==null),id=g+'_'+cn(lo).slice(0,10)+'_'+n;
  for(const a of closed){
   const b=d.ledger.find(z=>z.n===a.n&&z.net===null);
   assert(b&&a.t>b.t&&b.t>=b.signal+M);
   if(a.reason==='主动止盈')assert(a.net>=b.goal-1e-6);
   const t=b.t-M,level=b.s==='BTCUSDT'&&b.q<0?x[b.s].m.get(b.signal-M)[4]*1.008:null;
   if(level){
    const u=x[b.s].m.get(t);
    assert(b.t<b.signal+H);
    if(n[0]==='B'){
     assert(u[4]<u[1]&&u[4]<level);
     let found=false;
     for(let j=b.signal+M;j<t;j+=M)if(x[b.s].m.get(j)[2]>=level)found=true;
     assert(found);
    }else assert(u[2]>=level);
   }
   records.push({id,n,g,s:b.s,q:b.q,reason:b.reason,signal:cn(b.signal),entry:cn(b.t),exit:cn(a.t),price:b.fill,exitPrice:a.fill,why:a.reason,eq:b.eqBefore,margin:b.margin,goal:b.goal,stop:b.stop,take:b.take,net:a.net,fee:a.fee+b.fee,fund:a.fund,level});
  }
  const shorts=closed.filter(a=>a.q<0&&a.s==='BTCUSDT');
  out.push({id,n,g,lo:cn(lo),hi:cn(hi),count:d.entries,w:d.wins,net:d.eq-100,dd:d.dd*100,low:d.low,btc:shorts.length,bw:shorts.filter(a=>a.net>0).length,bnet:shorts.reduce((a,z)=>a+z.net,0),fees:d.fees,funding:d.funding,why:d.reason,tp:closed.filter(a=>a.reason==='主动止盈').length,ticks:d.count});
 }
}
const intervals=label==='main'?[['dev',begin,dt('2026-01-01')],['check',dt('2026-01-01'),dt('2026-12-01')],['recent',dt('2026-12-01'),until]]:[[label,begin,until]];
for(const [g,lo,hi] of intervals){
 for(let t=lo;t+15*day<=hi;t+=15*day)run(g,t,t+15*day);
 console.log(g,'done',out.length,'cases',records.length,'rows');
}
if(label==='main')run('probe',dt('2026-12-25')+21*H,until,true);
const f=path.join(base,label+(extra?'-retest':'')+'.json'),result=JSON.stringify({out,records,checks});
if(process.argv.includes('--save')&&!fs.existsSync(f))fs.writeFileSync(f,result);
assert(result===fs.readFileSync(f,'utf8'));
console.log('PASS',label,records.length,'closures',out.length,'cases',checks);
