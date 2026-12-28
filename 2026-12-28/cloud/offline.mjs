import fs from 'node:fs';
import assert from 'node:assert/strict';
import {step} from './logic.mjs';
import {validate,advance,M,Q} from './feed.mjs';
const pkt=JSON.parse(fs.readFileSync('../shadow/example.json'));
const initial=step({...pkt,lows:[]});assert.equal(initial.events.length,0);
assert.equal(Object.keys(initial.snapshot).length,4);
assert.throws(()=>step({...pkt,lows:[],state:initial.state}));
assert.throws(()=>validate({ts:0},{ts:1},123456));
const past=JSON.parse(fs.readFileSync('../shadow/sample-warm.json'));
const end=past.at(-1)[0]+M, t=end-13*Q;
const lowP=[];
for(let i=315;i<past.length-180;i+=15){
 if(past[i-1][4]<Math.min(...past.slice(i-315,i-15).map(r=>r[3])))lowP.push([past[i][0],Number(past[i+180][1]<past[i+6][1])]);
}
const tape=new Map(past.map(b=>[b[0],b]));
globalThis.fetch=async url=>{
 const at=+url.searchParams.get('after')-M;
 return Response.json({code:'0',data:[[...tape.get(at),'1']]});
};
const bars=[];for(let i=past.length-96*15;i<past.length;i+=15){
 let z=past.slice(i,i+15);
 bars.push([z[0][0],z[0][1],Math.max(...z.map(v=>v[2])),Math.min(...z.map(v=>v[3])),z.at(-1)[4]]);
}
const seed=await advance({last:t-50*Q,lows:lowP.filter(r=>r[0]<=t-50*Q)},{eth:bars,bar:end});
assert.deepEqual(seed.lows.filter(r=>r[0]>t-50*Q),lowP.filter(r=>r[0]>t-50*Q));assert.equal(seed.last,t);
const old=initial.state;old.last=pkt.t-3*M;
for(const d of Object.values(old.accounts)){d.start-=3*M;d.end-=3*M;d.last-=3*M;d.queue={BTCUSDT:{bar:d.last}}}
const r=step({...pkt,lows:[],state:old});assert(r.gap&&!r.fresh&&r.events.length===0);assert(Object.values(r.state.accounts).every(d=>!Object.keys(d.queue).length));
console.log('PASS closed bars, 4 separate accounts, duplicate minute, stale books, synthetic outage and feature continuity');
