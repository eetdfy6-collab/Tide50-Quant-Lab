// Additional diagnostics. EB fixed exits versus EBR, no reranking.
import {simulate} from './src/engine.mjs';
import {group as g,cn,begin,until,DAY} from './src/inputs.mjs';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {fileURLToPath} from 'node:url';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
assert(g==='all');
function store(f,data){
 const out='out/'+f+'.csv',b=Buffer.from('\ufeff'+data.join('\r\n')+'\r\n');
 if(process.argv.includes('--save')&&!fs.existsSync(out))fs.writeFileSync(out,b,{flag:'wx'});
 assert(fs.readFileSync(out).equals(b),out);
}
const w=['n,mode,from,to,count,w,net,low,dd'],periods=['n,mode,from,to,count,w,net,low,dd'];
const run=(n,f,l,h)=>{
 const r=simulate('L',l,h,100,f*5,f*6,1,{model:'C',turn:true,maker:f*2,E:n.includes('E'),B:n.includes('B'),R:n.includes('R')}).stat;
 assert(!r.breach&&r.minHead>0);
 return [n,f===1?'base':'double',cn(l),cn(h),r.n,r.w,...[r.net,r.low,r.dd].map(a=>+a.toFixed(9))].join(',');
};
for(const f of [1,2]){
 for(let l=begin;l+30*DAY<=until;l+=DAY)w.push(run('EB',f,l,l+30*DAY));
 for(let l=begin;l+90*DAY<=until;l+=90*DAY)for(const n of ['C','EB','EBR'])periods.push(run(n,f,l,l+90*DAY));
}
store('eb-windows',w);store('90days',periods);console.log('PASS EB rolling',w.length-1,'separate 90d',periods.length-1);
