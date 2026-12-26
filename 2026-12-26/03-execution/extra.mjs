// Report all remaining pre-declared strategies on the identical uninterrupted account, plus a paired 15-day check for H.
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {simulate} from './link/engine.mjs';
import {begin,until,cn,home,DAY,date,unseen} from './link/inputs.mjs';
const tag=unseen?'isolated':'continuous',dir=path.resolve(home,'..','..','out');
const stats=[],book=[],win=[],days={};
for(const fee of [5,10])for(const id of ['CP','LP','P','S','U']){
 const k=[tag,'all',id,fee,fee===5?6:12,1].join('_');
 const {stat:r,trades:a,dayEq}=simulate(id,begin,until,100,fee,fee===5?6:12,1);
 assert(!r.breach&&Math.abs(a.reduce((v,z)=>v+z.net,0)-r.net)<1e-6);
 for(const o of a){
  assert(o.margin<=o.before*.05+1e-7&&Math.abs(o.margin*100-o.notional)<1e-6&&o.goal>=4);
  if(o.why==='TP')assert(o.net>=o.goal);
  book.push({key:k,s:o.s,d:o.d,kind:o.kind,setup:cn(o.setup),original:cn(o.origin),signal:cn(o.signal),entryTime:cn(o.in),exitTime:cn(o.out),entryMs:o.in,exitMs:o.out,reason:o.why,before:o.before,margin:o.margin,N:o.notional,q:o.q,entry:o.entry,exit:o.exit,goal:o.goal,gross:o.gross,fee:o.fee,slip:o.slip,fund:o.funding,net:o.net,other:o.other});
 }
 days[k]=dayEq;
 stats.push({key:k,period:'all',id,lev:100,fee,slip:fee===5?6:12,delay:1,from:cn(begin),to:cn(until),n:r.n,w:r.w,wr:r.wr,net:r.net,end:100+r.net,dd:r.dd,min:r.low,avg:r.avg,raw:r.raw,fees:r.fees,slippage:r.slip,fund:r.funding,reb60:100+r.net+r.fees*.60,reb65:100+r.net+r.fees*.65,exposure:r.held,active:r.tps,minActive:r.minTake,btcNet:a.filter(x=>x.kind==='wait').reduce((v,z)=>v+z.net,0),denied:r.denied});
 console.log(tag,id,fee,r.n,r.net.toFixed(2),r.dd.toFixed(2));
}
for(let t=begin;t+15*DAY<=until;t+=DAY)for(const id of ['B','C','L','H']){
 const {stat:r}=simulate(id,t,t+15*DAY,100);
 assert(!r.breach);
 win.push({id:id==='B'?'A':id,start:cn(t),n:r.n,w:r.w,net:r.net,dd:r.dd,low:r.low});
}
function store(k,b){
 const f=path.join(dir,tag+'-extra.'+k);
 if(process.argv.includes('--save')&&!fs.existsSync(f))fs.writeFileSync(f,b,{flag:'wx'});
 assert(fs.readFileSync(f).equals(Buffer.from(b)));
}
for(const [k,list] of [['stats.csv',stats],['orders.csv',book],['15d.csv',win]]){
 const ks=Object.keys(list[0]);
 store(k,'\ufeff'+[ks.join(','),...list.map(o=>ks.map(s=>typeof o[s]==='number'?+o[s].toFixed(9):o[s]??'').join(','))].join('\r\n')+'\r\n');
}
store('daily.json',JSON.stringify(days)+'\n');console.log('PASS',tag,stats.length,book.length,win.length);
