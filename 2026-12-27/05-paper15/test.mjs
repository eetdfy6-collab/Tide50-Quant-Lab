import assert from 'node:assert/strict';
import {create,tick,check,finish,settle,SPAN,M,H,LIFE,pairs,LEVERAGE,F,SL} from './engine.mjs';
import {observe,pricePlan,resolveSignal} from './market.mjs';
const [BTC,ETH]=pairs;
const t0=Date.parse('2026-12-25T00:00:00+08:00');
const each=fn=>Object.fromEntries(pairs.map(s=>[s,fn(s)]));
const spec=each(s=>({step:s===BTC?.0001:.001,tick:s===BTC?.1:.01,minqty:.001,maxqty:100,maxLever:100}));
const px=(a=50000,b=1500)=>({BTCUSDT:a,ETHUSDT:b});
const ind=(s,t,p,d)=>({s,bar:t,atr:p*.004,reference:p,close:p,trend:d,v:4,er:.6,
 code:d?{B:d}:{},type:{B:'breakout'},start:{B:t},edges:{B:p*(1-.001*d)}});
function step(d,t,prices=px(),side={},extra={}){
 const bar=Math.floor(t/SPAN)*SPAN;
 tick(d,{t,quotes:each(s=>({price:prices[s],trade:prices[s],ts:t})),inds:each(s=>ind(s,bar,prices[s],side[s]||0)),rules:spec,...extra});
 check(d);
}
assert.equal(LEVERAGE,100);
let d=create(t0+M);
step(d,t0+M,px(),{[BTC]:1});assert.equal(d.entries,0);assert.equal(d.eq,100);
const a=t0+SPAN+M;
step(d,a,px(),{[BTC]:1,[ETH]:-1});
assert.equal(d.entries,2);assert.equal(d.ledger[0].eqBefore,100);assert(d.ledger[1].eqBefore<100);
for(const r of d.ledger){assert(r.margin<=r.eqBefore*.05);assert(r.margin>4.8&&r.notional<=500&&r.notional>480&&Math.abs(r.notional-r.margin*100)<1e-6)}
step(d,a+M,px(),{[BTC]:1,[ETH]:-1});assert.equal(d.entries,2);
settle(d,{s:BTC,t:a+M,rate:.0001,price:50000});const fee=d.funding;
settle(d,{s:BTC,t:a+M,rate:.0001,price:50000});assert(d.funding<0&&d.funding===fee);check(d);
step(d,a+2*M,px(50500,1500));assert(d.positions[BTC]?.protected);assert.equal(d.closed,0);
step(d,a+3*M,px(51750,1520));assert.equal(d.closed,2);assert.equal(d.wins,1);
assert(d.ledger.find(r=>r.reason==='主动止盈').net>=4);assert(d.ledger.some(r=>r.reason==='止损'));
step(d,t0+2*SPAN+M,px(),{[BTC]:1});assert.equal(d.entries,3);assert(d.ledger.at(-1).eqBefore!==100);
finish(d,d.end,'end');check(d);const snap=JSON.stringify(d);finish(d,d.end);assert.equal(JSON.stringify(d),snap);
assert.equal(d.finished-d.start,LIFE);
const limit=create(t0);
step(limit,a,px(),{[ETH]:1},{rules:each(s=>({...spec[s],maxLever:99}))});assert.equal(limit.entries,0);
const q=create(t0);
step(q,a,px(),{[BTC]:-1});assert(q.queue[BTC]&&q.entries===0);
step(q,a+M,px(50410),{[BTC]:-1},{candles:{[BTC]:[a,50000,50450,50000,50410]}});
assert(q.positions[BTC]?.q<0);assert.equal(q.positions[BTC].kind,'wait');
const z=create(t0);
step(z,a,px(),{[ETH]:1},{allow:false});assert.equal(z.entries,0);
const zero={...z,mode:'real'};assert.throws(()=>check(zero));
const r=Array.from({length:32},(_,j)=>[t0-(32-j)*SPAN,100,100.3,99.7,100]);
const h=Array.from({length:100},(_,j)=>[t0-(100-j)*H,80+j*.2,80+j*.2+.5,80+j*.2-.5,80+j*.2]);
r.at(-2)[2]=101;r.at(-2)[4]=100.8;r.at(-1)[2]=101.5;r.at(-1)[4]=101.4;
const v=Array.from({length:21},(_,j)=>[t0-(21-j)*SPAN,j===20?40:10]);
const pl=pricePlan(r,h);assert(pl.needed);
assert(!resolveSignal(BTC,pl,h,null,1,{}).code.B);
assert.equal(resolveSignal(BTC,pl,h,v,1,{}).code.B,1);
assert(!resolveSignal(BTC,pl,h,v,1,{},false).code.B);
console.log('PASS isolation, no backfill, two sides, 5% sizing, notional, funding, TP/SL, BTC wait, no duplicate, 15d expiry');
if(process.argv.includes('--public')){
 const fresh=create(Date.now()),cache={};
 const obs=await observe(fresh,cache);
 fresh.start=obs.t;fresh.last=obs.t;fresh.end=obs.t+LIFE;tick(fresh,obs);check(fresh);
 console.log('PASS public',fresh.eq,fresh.count,fresh.signalClose,fresh.entries,fresh.status);
}
