import {pathToFileURL} from 'node:url';import assert from 'node:assert/strict';
const file=f=>pathToFileURL(process.argv[2]+'/'+f);
const {createPaper,refresh}=await import(file('okx.mjs'));
const {pairs,M,H,FIVE,check,advance,settle,finish}=await import(file('engine.mjs'));
const {SPAN,FROM,UNTIL,RUN}=await import(file('rules.mjs'));
const map=fn=>Object.fromEntries(pairs.map((s,j)=>[s,fn(s,j)]));
let history=0,recent=0,mode='ok',allSetup=false,drop=false;let t=FROM+H+30000,fail=false,setup=false,requests=0,marks=0,unconfirmed=false;
Date.now=()=>t;
global.fetch=async(url,opts)=>{
 assert.equal(opts.method,'GET');assert.equal(url.origin,'https://www.okx.com');
 const q=url.searchParams,instId=q.get('instId'),path=url.pathname.split('/').at(-1);
 const obj={instId,instType:'SWAP'},stop=Number(q.get('after')),n=Number(q.get('limit')),span=q.get('bar')==='1H'?H:SPAN;
 if(path==='candles'||path==='history-candles'){
  const hist=path==='history-candles';hist?history++:recent++;
  if(mode==='limited'&&hist||mode==='both')return new Response('',{status:429});
  if(mode==='bad'&&hist)return Response.json({code:'0',data:[['1']]});
  if(mode==='late'){t+=300000}
  if(mode==='drop'&&hist)throw new Error('timeout');
  requests++;
  if(fail)return new Response('',{status:429,headers:{'Retry-After':'90'}});
 }
 if(path==='mark-price-candles'&&span===SPAN)marks++;
 const data=path==='mark-price-candles'?Array.from({length:n},(_,j)=>[stop-span*(j+1),100,span===H?(j===0?101:100):j<2&&setup&&(allSetup||instId.startsWith('BTC'))?100.9:100.3,span===H?99:99.7,span===H?(j===0?101:100):j<2&&setup&&(allSetup||instId.startsWith('BTC'))?(j?100.5:100.7):100,'1']):
 (path==='candles'||path==='history-candles')?Array.from({length:n},(_,j)=>[stop-span*(j+1),100,101,99,100,j?'10':'15',1,1,unconfirmed?'0':'1']):
 path==='instruments'?[{...obj,state:'live',ctType:'linear',ctValCcy:instId.split('-')[0],settleCcy:'USDT',lever:50,ctVal:.01,ctMult:1,minSz:1,lotSz:1,maxMktSz:100000,tickSz:.01}]:
 path==='funding-rate-history'?[{...obj,fundingTime:Math.floor(t/H)*H,realizedRate:.0001}]:
 path==='mark-price'?[{...obj,markPx:setup?100.7:100,ts:t}]:null;
 assert(data);return Response.json({code:'0',data});
};
const seed=createPaper();let c=await refresh(seed,null);seed.cloudCount=1;
check(seed,t);assert.equal(seed.end,UNTIL);assert.equal(seed.version,RUN);assert.equal(seed.signalClose,t-30000);
assert.equal(requests,0);assert.equal(marks,5);assert.equal(seed.volumeStats.skipped,0);
const test=structuredClone(seed);
const t0=t;
async function probe(which,all=false){
 mode=which; setup=true;allSetup=all;t=t0+SPAN;history=recent=0;
 const d=structuredClone(seed),cache=await refresh(d,structuredClone(c));check(d,t);
 return [d,cache];
}
{
 const [d,cache]=await probe('ok');
 assert.equal(history,1);assert.equal(recent,0);assert.equal(d.accounts.long.entries,1);
 assert.equal(d.volume23.valid,1);assert.equal(d.volumeStats.candidates,1);
 t+=M;await refresh(d,cache);assert.equal(d.accounts.long.entries,1);assert.equal(history,1);
}
for(const reason of ['limited','drop','bad']){
 const [d]=await probe(reason,true);
 assert.equal(d.accounts.long.entries,5);assert.equal(d.volume23.fallback,5);
 assert.equal(history,1);assert.equal(recent,5);
 assert.equal(d.volumeStats.limited,reason==='limited'?1:0);
}
{
 const [d,cache]=await probe('both',true);
 assert.equal(history,1);assert.equal(recent,1);
 assert.equal(d.accounts.long.entries,0);assert.equal(d.volume23.candidates,5);
 mode='ok';t+=M;await refresh(d,cache);
 assert.equal(d.accounts.long.entries,5);assert.equal(d.volume23.valid,5);assert.equal(d.volume23.expired,0);
}
{
 fail=true;const [d,cache]=await probe('ok');
 assert.equal(history,1);assert.equal(recent,0);
 fail=false;t+=M;const c1=await refresh(d,cache);assert.equal(history,1);assert.equal(recent,0);
 t+=M;await refresh(d,c1);assert.equal(d.accounts.long.entries,1);assert.equal(history,2);
}
{
 unconfirmed=true;const [d,cache]=await probe('ok');
 assert.equal(d.accounts.long.entries,0);assert.equal(d.volume23.valid,0);
 unconfirmed=false;t+=5*M;await refresh(d,cache);assert.equal(d.volumeStats.expired,1);
 assert.equal(d.accounts.long.entries,0);
}
{
 const [d]=await probe('late');assert.equal(d.volume23.expired,1);assert.equal(d.accounts.long.entries,0);
}
mode='ok';t=t0+6*M;setup=false;allSetup=false;
const diag=structuredClone(seed);const clean=await refresh(diag,structuredClone(c));
assert.equal(diag.volume23.probe.ok,true);assert.equal(diag.volumeStats.requests,0);
assert.equal(diag.volume23.candidates,0);assert.equal(diag.accounts.long.entries,0);
console.log('PASS history, 429, failover, partial batch, expiry, Retry-After, zero synthetic trades, diagnostic isolation');
t+=SPAN;
const rules=c.rules;
function tick(d,time,dir,prices=()=>100,bar=time,allow=true){
 const inds=dir===null?null:map((s,j)=>({side:dir,trend:dir,close:100,atr:.5,volumeRatio:2,edge:99,setup:'qa',bar,span:SPAN}));
 advance(d,time,inds,map((s,j)=>({price:prices(s,j),rate:.0001,ts:time})),rules,allow);check(d,time)
}
for(const side of [1,-1]){
 const k=side>0?'long':'short',other=side>0?'short':'long';
 const d=structuredClone(seed);tick(d,t,side);
 const a=d.accounts[k];assert.equal(a.entries,5);assert.equal(d.accounts[other].entries,0);
 for(const p of Object.values(a.positions)){
  assert.equal(Math.sign(p.qty),side);assert(Math.abs(p.qty*p.entry-150*side)<1e-9);assert.equal(p.dist,.01)
 }
 const moved=structuredClone(d);
 tick(moved,t+M,null,()=>100+side*1.25);
 for(const p of Object.values(moved.accounts[k].positions)){
  assert.equal(p.protected,side>0);
  if(side>0)assert(Math.abs(p.stop/p.entry-1.0025)<.0002)
 }
 tick(moved,t+2*M,null,()=>100);
 assert.equal(moved.accounts[k].closed,side>0?5:0);
 const bad=structuredClone(d);bad.accounts[k].ledger[0][3]*=-1;assert.throws(()=>check(bad,t));
 const time=structuredClone(d);tick(time,t+2*H,null);assert.equal(time.accounts[k].closed,0);tick(time,t+12*H,null);
 assert.equal(time.accounts[k].closed,5);assert.equal(time.accounts[k].ledger.at(-1)[8],'持仓超时');
 const stop=structuredClone(d);tick(stop,t+M,side,(s,j)=>100+(j===0?3:-3)*side,t);
 assert.equal(stop.accounts[k].closed,5);assert.equal(stop.accounts[k].entries,5);
 assert.equal(stop.accounts[k].ledger[5][8],'止盈');assert.equal(stop.accounts[k].ledger[6][8],'止损');
 tick(stop,t+SPAN,side);assert.equal(stop.accounts[k].entries,10);
 settle(d,'BTCUSDT',t+M,.0001,100);tick(d,t+SPAN,-side);
 assert.equal(a.closed,5);assert.equal(d.accounts[other].entries,5);
 assert.equal(Math.sign(a.funding),-side);
 finish(d,UNTIL,'test');assert(d.complete);for(const v of Object.values(d.accounts)){
  assert(!Object.keys(v.positions).length);assert(Math.abs(v.eq-50-v.ledger.reduce((n,r)=>n+(r[7]||0),0))<1e-8)
 }
}
for(const dir of [0,1,-1,NaN,undefined]){
 const d=structuredClone(seed);tick(d,t,dir,()=>100,t-5*M);
 assert(!d.accounts.long.entries&&!d.accounts.short.entries)
}
console.log('PASS dual sides, per-account 5, 150U, independent cash, expiry, partial 429, volume, no duplicate, reversal, funding, ledger, 12h, TP/SL');

const {derive}=await import(file('rules.mjs'));
for(const dir of [1,-1]){
 const end=FROM+120*H;
 const hr=Array.from({length:100},(_,j)=>[end-(100-j)*H,100,101,99,100+(j===99?dir:0)]);
 const rows=Array.from({length:32},(_,j)=>[end-(32-j)*SPAN,100,j>=30&&dir>0?100.9:100.3,j>=30&&dir<0?99.1:99.7,100+dir*(j===31?.7:j===30?.5:0)]);
 for(const v of [1.49,1.5,2.99,3,4]){
  const vol=Array.from({length:21},(_,j)=>[end-(21-j)*SPAN,j===20?v:1]);
  const z=derive(rows,hr,vol);assert.equal(z.side,v>=(dir>0?1.5:3)?dir:0,z.reason);
 }
}
console.log("PASS asymmetric volume boundaries, long minute stop and unchanged short stop");
