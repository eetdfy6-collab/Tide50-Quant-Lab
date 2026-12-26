// Post hoc. Five largest C trades in the partial December. Re-run excluding that month.
import {simulate} from './src/engine.mjs';
import {begin,group,cn} from './src/inputs.mjs';
import {fileURLToPath} from 'node:url';
import fs from 'node:fs';import assert from 'node:assert/strict';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
assert(group==='full');
const end=Date.parse('2026-12-01T00:00:00+08:00'),out=['model,cost,start,stop,n,w,end,dd,low,btcN,btcPnl'];
for(const n of ['W','PW','T','I','C','D','B','TZ','PZ'])for(const f of [1,2]){
 const {stat:r,trades}=simulate(n.endsWith('Z')?'LZ':'L',begin,end,100,f*5,f*6,1,{model:n,turn:true,maker:f*2});
 const a=trades.filter(p=>p.s==='BTCUSDT'&&p.d<0);
 assert(!r.breach&&trades.every(p=>p.out<=end));
 out.push([n,f===1?'base':'double',cn(begin),cn(end),r.n,r.w,...[100+r.net,r.dd,r.low,a.length,a.reduce((x,v)=>x+v.net,0)].map(q=>+q.toFixed(9))].join(','));
 if(n==='C'||n==='T')console.log(out.at(-1));
}
const p='out/fullmonths.csv',buf=Buffer.from('\ufeff'+out.join('\r\n')+'\r\n');
if(process.argv.includes('--save')&&!fs.existsSync(p))fs.writeFileSync(p,buf,{flag:'wx'});
assert(fs.readFileSync(p).equals(buf));console.log('PASS post hoc',out.length-1);
