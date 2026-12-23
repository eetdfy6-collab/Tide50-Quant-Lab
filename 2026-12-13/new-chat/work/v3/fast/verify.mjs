import {derive} from '../../../outputs/Tide50Cloud/rules.mjs';
import {derive as old} from '../before-fast/rules.mjs';
import {evaluate} from './rules.mjs';
import {advance,check,M,FIVE} from '../../../outputs/Tide50Cloud/engine.mjs';
import {advance as previous} from '../before-fast/engine.mjs';
import assert from 'node:assert/strict';
import fs from 'node:fs';
const read=f=>JSON.parse(fs.readFileSync(new URL(f,import.meta.url)));
const live=read('../before-fast/snapshot.json'),before=structuredClone(live);
const stamp=live.last+M;
const all=f=>Object.fromEntries(Object.keys(live.quotes).map(s=>[s,f(s)]));
const px=all(s=>({price:live.quotes[s].price,ts:stamp,rate:0}));
const rules=all(()=>({tick:.0001,minqty:.000001,maxqty:1e6,minimum:0}));
const signal=all(s=>({breakout:{model:'reclaim',bar:stamp,span:FIVE,close:px[s].price,side:1,atr:px[s].price*.004,trend:1,setup:'sample'}}));
advance(live,stamp,signal,px,rules);previous(before,stamp,signal,px,rules);
assert.deepEqual(live.accounts.base,before.accounts.base);assert.equal(live.accounts.breakout.ledger.length,10);
check(live,stamp);
let n=0,buys=0,sells=0;
for(const s of Object.keys(px)){
 const {bars}=read('../../v3data/'+s+'.json'),hrs=[];
 for(let i=0;i<bars.length;i+=12){const q=bars.slice(i,i+12);hrs.push([q[0][0],q[0][1],Math.max(...q.map(r=>r[2])),Math.min(...q.map(r=>r[3])),q.at(-1)[4]]);}
 for(let j=12*100;j<bars.length;j++){
  const h=Math.floor(j/12),f=bars.slice(j-100,j),q=hrs.slice(h-100,h);
  const a=derive(f,q),b=old(f,q),trial=evaluate(f,q,'edge-drive',FIVE);
  assert.deepEqual(a.base,b.base);assert.deepEqual({...a.breakout,setup:''},{...trial,setup:''});
  if(a.breakout.side>0)buys++;if(a.breakout.side<0)sells++;n++;
 }
}
assert(buys&&sells);
console.log('PASS same base positions and signals, old signal skipped, production matches replay',n,buys,sells);
