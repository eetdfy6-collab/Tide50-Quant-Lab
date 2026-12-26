// Retrospective only. Hold stopped range fills until the first other existing exit.
// Frozen entries and quantities. No reinvestment, no change to account or model.
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {home,cn,M,H,Q,x,extra,unseen,until,funds} from './src/inputs.mjs';
const dir=path.resolve(home,'..','..','..','out'), group=extra?'fresh':unseen?'isolated':'continuous';
const csv=fs.readFileSync(path.join(dir,group+'-orders.csv'),'utf8').trim().split(/\r?\n/).map(r=>r.split(','));
const head=csv.shift(),a=csv.filter(r=>r[0]===group+'_all_LV_5_6_1').map(r=>Object.fromEntries(head.map((k,j)=>[k,r[j]])));
const out=[];
for(const z of a.filter(z=>z.second==='1'&&z.why==='SL')){
 const s=z.s,d=+z.d,q=+z.q,entry=+z.entry,net=+z.net,end=+z.exitMs,T=+z.entryMs;
 const start= Math.floor(end/M)*M+M,limit=Math.min(T+12*H,until),b=x[s];
 const anchor=Date.parse(z.setup.replace(' ','T')+':00+08:00');
 const band=Array.from({length:360},(_,i)=>b.m.get(anchor-375*M+i*M));
 assert(band[0][0]===anchor-375*M&&band.at(-1)[0]===anchor-16*M);
 const edge=d>0?Math.min(...band.map(r=>r[3])):Math.max(...band.map(r=>r[2]));
 assert(d*(edge-z.stop)>0);
 let f=+z.fund,worst=net,best=net,first=null;
 const markout=(raw)=>{const exit=raw*(1-d*.0006);return q*(exit-entry)-.0005*(+z.N+Math.abs(q)*exit)+f};
 for(let t=start;t<=limit;t+=M){
  if(funds.has(t))for(const fund of funds.get(t))if(fund.s===s)f-=q*fund.price*fund.rate;
  const last=t===until,mark=b.m.get(last?t-M:t)[last?4:1],raw=b.tick.get(last?t-M:t)[last?4:1],v=markout(raw);
  const why=last?'END':d*(mark-z.take)>=0&&v>=+z.goal?'TP':t%Q===0&&d*(b.m.get(t-M)[4]-edge)<0?'OUT':t===limit?'TIME':'';
  if(v>=0&&first===null&&!last)first=t;
  worst=Math.min(worst,v);best=Math.max(best,v);
  if(why){
   out.push({s,d,entry:z.entryTime,sl:z.exitTime,original:net,edge,first:first?cn(first):'',exit:cn(t),reason:why,net:v,delta:v-net,worst,best});
   break;
  }
 }
}
assert(out.length===a.filter(z=>z.second==='1'&&z.why==='SL').length);
const keys=Object.keys(out[0]),p=path.join(dir,group+'-after.csv');
const buf=Buffer.from('\ufeff'+[keys.join(','),...out.map(r=>keys.map(k=>typeof r[k]==='number'?+r[k].toFixed(9):r[k]).join(','))].join('\r\n')+'\r\n');
if(process.argv.includes('--save')&&!fs.existsSync(p))fs.writeFileSync(p,buf,{flag:'wx'});
assert(fs.readFileSync(p).equals(buf));
console.log(group,'stops',out.length,'TP',out.filter(z=>z.reason==='TP').length,'positive',out.filter(z=>z.net>0).length,'break even',out.filter(z=>z.first).length, 'orig',out.reduce((n,z)=>n+z.original,0),'later',out.reduce((n,z)=>n+z.net,0),'worst',Math.min(...out.map(z=>z.worst)));
