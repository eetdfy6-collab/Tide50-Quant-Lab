import {pathToFileURL} from 'node:url';import assert from 'node:assert/strict';
const file=f=>pathToFileURL(process.argv[2]+'/'+f);
const {createPaper,refresh}=await import(file('okx.mjs'));
const {pairs,M,H,FIVE,check,advance,settle,finish}=await import(file('engine.mjs'));
const {SPAN,FROM,UNTIL,RUN}=await import(file('rules.mjs'));
const map=fn=>Object.fromEntries(pairs.map((s,j)=>[s,fn(s,j)]));
let t=FROM+H+30000,fail=false;
Date.now=()=>t;
global.fetch=async(url,opts)=>{
 assert.equal(opts.method,'GET');assert.equal(url.origin,'https://www.okx.com');
 const q=url.searchParams,instId=q.get('instId'),path=url.pathname.split('/').at(-1);
 const obj={instId,instType:'SWAP'},stop=Number(q.get('after')),n=Number(q.get('limit')),span=q.get('bar')==='1H'?H:SPAN;
 if(path==='candles'&&fail&&instId.startsWith('BTC'))return new Response('',{status:429});
 const data=path==='mark-price-candles'?Array.from({length:n},(_,j)=>[stop-span*(j+1),100,101,99,100,'1']):
 path==='candles'?Array.from({length:n},(_,j)=>[stop-span*(j+1),100,101,99,100,j?10:15,1,1,'1']):
 path==='instruments'?[{...obj,state:'live',ctType:'linear',ctValCcy:instId.split('-')[0],settleCcy:'USDT',lever:50,ctVal:.01,ctMult:1,minSz:1,lotSz:1,maxMktSz:100000,tickSz:.01}]:
 path==='funding-rate-history'?[{...obj,fundingTime:Math.floor(t/H)*H,realizedRate:.0001}]:
 path==='mark-price'?[{...obj,markPx:100,ts:t}]:null;
 assert(data);return Response.json({code:'0',data});
};
const seed=createPaper();let c=await refresh(seed,null);seed.cloudCount=1;
check(seed,t);assert.equal(seed.end,UNTIL);assert.equal(seed.version,RUN);assert.equal(seed.signalClose,t-30000);
t+=SPAN;fail=true;c=await refresh(seed,c);assert(seed.message.includes('429'));assert.equal(seed.signalClose,t-SPAN-30000);
t+=M;fail=false;c=await refresh(seed,c);check(seed,t);assert.equal(seed.message,'');
assert.equal(seed.signalClose,t-M-30000);assert.equal(seed.quotes.BTCUSDT.volumeRatio,1.5);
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
