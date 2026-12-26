import {simulate} from './src/thin.mjs';
import {begin,until,group} from './src/inputs.mjs';
import {fileURLToPath} from 'node:url';
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
assert(group==='joined');
const rows=['mode,retain,seed,n,w,limits,net,end,dd,low'];
const cache=new Map();
for(const k of [100,75,50]){
 for(let seed=0;seed<(k===100?1:100);seed++){
  const accept=(s,d,t)=>{
   const key='PW/'+s+'/'+d+'/'+t+'/'+seed;
   if(!cache.has(key))cache.set(key,createHash('sha256').update(key).digest().readUInt32BE(0)/4294967296);
   return cache.get(key)<k/100;
  };
  for(const multiple of [1,2]){
   const mode=multiple===1?'base':'double';
   const {stat:r,trades}=simulate('L',begin,until,100,5*multiple,6*multiple,1,{passive:true,turn:true,maker:2*multiple,accept});
   assert(!r.breach&&r.lev===100);
   for(const z of trades)if(z.passive)assert(accept(z.s,z.d,z.signal));
   rows.push([mode,k,seed,r.n,r.w,trades.filter(z=>z.passive).length,...[r.net,r.net+100,r.dd,r.low].map(n=>+n.toFixed(9))].join(','));
  }
  if(seed%25===0)console.log('PASS paths',k,seed);
 }
}
fs.mkdirSync('out',{recursive:true});
const f='out/thin.csv',b=Buffer.from('\ufeff'+rows.join('\r\n')+'\r\n');
if(process.argv.includes('--save')&&!fs.existsSync(f))fs.writeFileSync(f,b,{flag:'wx'});
assert(fs.readFileSync(f).equals(b));console.log('PASS paths',rows.length-1);
