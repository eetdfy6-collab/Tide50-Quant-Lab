import assert from 'node:assert/strict';
import {check,policy,migratePaper,tick,create,M,SPAN,pairs} from '../02-range/evidence/updated/engine.mjs';
import * as prior from '../02-range/evidence/old/engine.mjs';
// Synthetic unlevered starting snapshot. Never load a private service configuration.
const snap=prior.create(Date.parse('2026-12-25T21:04:07+08:00'));
prior.check(snap);
assert.deepEqual(policy,{...prior.policy,leverage:100});
const run=structuredClone(snap),at=snap.last+1000;
assert(migratePaper(run,at));check(run);
assert.equal(run.policy.leverage,100);
assert(!migratePaper(run,at+60000));check(run);
for(const k of Object.keys(snap))if(!['policy','events'].includes(k))assert.deepEqual(snap[k],run[k],k);
const both=f=>Object.fromEntries(pairs.map(s=>[s,f(s)])),[BTC,ETH]=pairs;
const mock=(acc,t,asset=BTC)=>{
 const price=s=>s===BTC?50000:1500,bar=Math.floor(t/SPAN)*SPAN;
 const args={t,quotes:both(s=>({price:price(s),trade:price(s),ts:t})),inds:both(s=>({s,bar,atr:price(s)*.004,reference:price(s),close:price(s),trend:1,v:4,er:.6,code:s===asset?{B:1}:{},type:{B:'breakout'},start:{B:bar},edges:{B:price(s)*.999}})),rules:both(s=>({step:s===BTC?.0001:.001,tick:s===BTC?.1:.01,minqty:.001,maxqty:100,maxLever:100}))};
 (acc.policy.leverage===30?prior.tick:tick)(acc,args);
};
const t=Math.ceil(run.last/SPAN)*SPAN+M;
const legacy=prior.create(t-2*M);
mock(legacy,t);prior.check(legacy);assert.equal(legacy.entries,1);
const original=structuredClone(legacy.ledger[0]);migratePaper(legacy,t+1);check(legacy);
mock(legacy,t+M,ETH);check(legacy);assert.equal(legacy.entries,2);assert.deepEqual(legacy.ledger[0],original);
const [o,n]=legacy.ledger;assert(Math.abs(o.notional/o.margin-30)<1e-7&&Math.abs(n.notional/n.margin-100)<1e-7);
const test=create(t-2*M);mock(test,t);check(test);const a=test.ledger[0];assert(a.notional>490&&a.notional<=500&&a.margin<=5&&a.goal>=4);
assert.throws(()=>check({...run,policy:{...run.policy,leverage:30}}));
console.log('PASS synthetic ledger, expiry, idempotent migration, no resizing open trades, new 100x',a.margin.toFixed(6),a.notional.toFixed(6));
