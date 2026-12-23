import {pathToFileURL} from 'node:url';import assert from 'node:assert/strict';
const file=f=>pathToFileURL(process.argv[2]+'/'+f);
const {createPaper,refresh}=await import(file('okx.mjs'));
const {pairs,M,H,FIVE,check,advance,settle,finish}=await import(file('engine.mjs'));
const {SPAN,FROM,UNTIL,RUN}=await import(file('rules.mjs'));
const map=fn=>Object.fromEntries(pairs.map((s,j)=>[s,fn(s,j)]));
let t=FROM+H+30000,fail=false,setup=false,requests=0,marks=0,unconfirmed=false;
Date.now=()=>t;
global.fetch=async(url,opts)=>{
 assert.equal(opts.method,'GET');assert.equal(url.origin,'https://www.okx.com');
 const q=url.searchParams,instId=q.get('instId'),path=url.pathname.split('/').at(-1);
 const obj={instId,instType:'SWAP'},stop=Number(q.get('after')),n=Number(q.get('limit')),span=q.get('bar')==='1H'?H:SPAN;
 if(path==='candles'){
  requests++;
  if(fail)return new Response('',{status:429,headers:{'Retry-After':'90'}});
 }
 if(path==='mark-price-candles'&&span===SPAN)marks++;
 const data=path==='mark-price-candles'?Array.from({length:n},(_,j)=>[stop-span*(j+1),100,span===H?(j===0?101:100):j<2&&setup?100.9:100.3,span===H?99:99.7,span===H?(j===0?101:100):j<2&&setup?(j?100.5:100.7):100,'1']):
 path==='candles'?Array.from({length:n},(_,j)=>[stop-span*(j+1),100,101,99,100,j?'10':'15',1,1,unconfirmed?'0':'1']):
 path==='instruments'?[{...obj,state:'live',ctType:'linear',ctValCcy:instId.split('-')[0],settleCcy:'USDT',lever:50,ctVal:.01,ctMult:1,minSz:1,lotSz:1,maxMktSz:100000,tickSz:.01}]:
 path==='funding-rate-history'?[{...obj,fundingTime:Math.floor(t/H)*H,realizedRate:.0001}]:
 path==='mark-price'?[{...obj,markPx:setup?100.7:100,ts:t}]:null;
 assert(data);return Response.json({code:'0',data});
};
const seed=createPaper();let c=await refresh(seed,null);seed.cloudCount=1;
check(seed,t);assert.equal(seed.end,UNTIL);assert.equal(seed.version,RUN);assert.equal(seed.signalClose,t-30000);
assert.equal(requests,0);assert.equal(marks,5);assert.equal(seed.volumeStats.skipped,5);
const test=structuredClone(seed);
t+=SPAN;setup=true;fail=true;let cache=await refresh(test,c);
check(test,t);assert(test.message.includes('429'));assert.equal(requests,1);assert.equal(marks,10);
assert.equal(test.signalClose,seed.signalClose);assert.equal(test.accounts.long.entries,0);
const expired=structuredClone(test),cached=structuredClone(cache);
assert.equal(Object.keys(cache.pending).length,5);
t+=M;fail=false;cache=await refresh(test,cache);assert.equal(requests,1);
t+=M;cache=await refresh(test,cache);assert.equal(requests,6);
assert.equal(test.accounts.long.entries,5);assert.equal(test.accounts.short.entries,0);
assert.equal(marks,10);assert.equal(test.signalClose,t-2*M-30000);
t+=M;cache=await refresh(test,cache);assert.equal(requests,6);
check(test,t);
console.log('PASS 5 candidates one 429, no burst and one recovery per asset');
