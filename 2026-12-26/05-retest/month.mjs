import {simulate} from './src/engine.mjs';
import {begin,until,group,cn,DAY} from './src/inputs.mjs';
import {fileURLToPath} from 'node:url';
import fs from 'node:fs';import assert from 'node:assert/strict';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
assert(group==='joined');
const a=['model,cost,from,to,opens,wins,winrate,pnl,ending,low,dd,btcshort,marginHead,stoploss,takeprofit,fees,slip,funding'];
for(const n of ['L','W','P','PW','A'])for(const factor of [1,2]){
 const values=[];
 for(let start=begin;start+30*DAY<=until;start+=DAY){
  const end=start+30*DAY;
  const {stat:r,trades}=simulate(n==='A'?'B':'L',start,end,100,factor*5,factor*6,1,{maker:factor*2,passive:n.startsWith('P'),turn:n.includes('W')});
  assert(!r.breach&&r.minHead>0&&r.low<=Math.min(100,100+r.net)+1e-6);
  for(const p of trades){
   assert(p.signal>=start&&p.setup>=start&&p.in>=start&&p.out<=end);
   if(p.why==='TP')assert(p.net>=Math.max(4,p.margin*.8)-1e-7);
  }
  values.push([n,factor===1?'base':'double',cn(start),cn(end),r.n,r.w,r.wr??'',r.net,100+r.net,r.low,r.dd,trades.filter(p=>p.s==='BTCUSDT'&&p.d===-1).length,r.minHead,trades.filter(p=>p.why==='SL').length,r.tps,r.fees,r.slip,r.funding]);
 }
 assert(values.length===572);
 for(const v of values)a.push(v.map(q=>typeof q==='number'?+q.toFixed(9):q).join(','));
 console.log(n,factor,values.length,values.filter(v=>v[8]<100).length,values.filter(v=>v[9]<70).length,values.filter(v=>v[9]<50).length,Math.min(...values.map(v=>v[8])),Math.min(...values.map(v=>v[9])));
}
const b=Buffer.from('\ufeff'+a.join('\r\n')+'\r\n'),f='out/30days.csv';
if(process.argv.includes('--save')&&!fs.existsSync(f))fs.writeFileSync(f,b,{flag:'wx'});
assert(fs.readFileSync(f).equals(b));console.log('PASS 30D',a.length-1);
