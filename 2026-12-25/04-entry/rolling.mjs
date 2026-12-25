import fs from 'node:fs';
import assert from 'node:assert/strict';
import {simulate} from './engine.mjs';
import {home,begin,until,DAY} from './inputs.mjs';
import path from 'node:path';
const controls=fs.readFileSync(path.join(home,'core/windows.csv'),'utf8').trim().split(/\r?\n/).slice(1).map(r=>r.split(','));
let checked=0;
const rows=[['lev','id','fee','slip','lo','hi','trades','wins','net','balance','end65','drawdown','minEq','breach','lowestTP']];
for(const lev of [30,100]){
 for(const id of 'ABHIJ')for(const [fee,slip] of [[5,6],[10,12]]){
  let n=0;
  for(let a=begin;a+15*DAY<=until;a+=DAY){
   const {stat:r}=simulate(id,a,a+15*DAY,lev,fee,slip);
   if(id==='A'&&fee===5){
    const z=controls.find(v=>v[0]===String(lev)&&v[1]===r.lo);
    assert(z&&Math.abs(+z[6]-(100+r.net))<1e-5&&Math.abs(+z[9]-r.dd)<1e-5&&+z[3]===r.n&&+z[4]===r.w);
    checked++;
   }
   rows.push([lev,id,fee,slip,r.lo,r.hi,r.n,r.w,r.net,r.breach?null:100+r.net,r.breach?null:100+r.net+.65*r.fees,r.dd,r.low,r.breach?.at,r.minTake]);
   n++;
  }
  assert.equal(n,191);console.log(lev,id,fee,n);
 }
}
assert.equal(checked,382);
const raw='\ufeff'+rows.map(z=>z.map(v=>typeof v==='number'?Number(v.toFixed(8)):v??'').join(',')).join('\r\n')+'\r\n';
const p=path.join(home,'windows.csv');
if(process.argv.includes('--save')&&!fs.existsSync(p))fs.writeFileSync(p,raw,{flag:'wx'});
assert.equal(fs.readFileSync(p,'utf8'),raw);
console.log('PASS windows',rows.length-1,checked,'matched');
