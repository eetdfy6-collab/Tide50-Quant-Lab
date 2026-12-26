// Post-hoc diagnostics, never feed back to primary results.
import {simulate} from './src/bound.mjs';
import {begin,until,group,cn,DAY} from './src/inputs.mjs';
import {fileURLToPath} from 'node:url';
import fs from 'node:fs';import assert from 'node:assert/strict';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
assert(group==='joined');
const out=['which,n,mode,wick,oneSide,count,w,net,end,dd,min,same,outside'];
const cases=[['all',begin,until],['mayjun',begin,Date.parse('2025-07-01T00:00:00+08:00')]];
for(const [which,l,h] of cases)for(const m of ['L','W','PW'])for(const costs of [1,2])for(const [wick,oneSide] of [['ref',false],['clip',false],['bad',false],['ref',true]]){
 const {stat:r,outOfTape}=simulate('L',l,h,100,5*costs,6*costs,1,{turn:m!=='L',passive:m==='PW',maker:2*costs,oneSide,wick});
 assert(!r.breach&&(!oneSide||!r.collisions));
 out.push([which,m,costs===1?'base':'double',wick,+oneSide,r.n,r.w,...[r.net,100+r.net,r.dd,r.low].map(n=>+n.toFixed(9)),r.collisions,outOfTape].join(','));
}
const f='out/bounds.csv',b=Buffer.from('\ufeff'+out.join('\r\n')+'\r\n');
if(process.argv.includes('--save')&&!fs.existsSync(f))fs.writeFileSync(f,b,{flag:'wx'});
assert(fs.readFileSync(f).equals(b));console.log('PASS stress',out.length-1);
for(const l of out.filter(r=>r.includes(',PW,base,')))console.log(l);
