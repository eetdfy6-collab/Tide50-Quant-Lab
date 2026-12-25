// Re-run the same candidate with both symbols permitted concurrently, including in risk-size tests.
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {pathToFileURL,fileURLToPath} from 'node:url';
const dir=path.dirname(fileURLToPath(import.meta.url));
const read=n=>fs.readFileSync(path.join(dir,n),'utf8');
const uri=n=>pathToFileURL(path.join(dir,n)).href;
const inline=s=>'data:text/javascript;base64,'+Buffer.from(s).toString('base64');
let main=read('compare.mjs').split('const controls=')[0].replace("from './adaptive.mjs'","from '"+uri('adaptive.mjs')+"'").replace('fileURLToPath(import.meta.url)','fileURLToPath("'+uri('compare.mjs')+'")');
main=main.replace("const {simulate}=await mod(sim);","const {offersAt,derive:candidate}=await import('"+uri('candidate.mjs')+"');");
const inject="if(mode==='surge')assert.deepEqual(candidate(r,h,v),a);";
main=main.replace("const counts=", "const {derive:candidate}=await import('"+uri('candidate.mjs')+"');const counts=").replace("const {offersAt,derive:candidate}",'const {offersAt}').replace("assert.equal(pre.side,0);",inject+"assert.equal(pre.side,0);");
main+=extension.toString().split('\n').slice(1,-1).join('\n');
async function extension(){
 const i=sim.indexOf('  if(allow)for(const s of want){');
 const j=sim.indexOf('   if(pos.size>=cap)',i);
 assert(i>0&&j>i);
 sim=sim.slice(0,i)+
 "  const offers=offersAt({t,queue,marks:x,indicators:ind,held:pos,used,candidates:allow?want:[],delay,mode:id});\n  for(const s of pairs){\n   if(!offers.has(s))continue;\n"+sim.slice(j);
 sim="const offersAt="+offersAt.toString()+";\nconst allowed=new Set(['BTCUSDT','ETHUSDT']);\n"+sim;
 sim=sim.replace('const pos=new Map(),','const queue=new Map(),pos=new Map(),')
 .replace('if(!pos.size&&!want.length)','if(!pos.size&&!want.length&&!queue.size)')
 .replace('if(!pos.size&&!allow)','if(!pos.size&&!allow&&!queue.size)')
 .replace('const i=ind[s],d=i.code[id],r=lots[s]','const i=offers.get(s),d=i.code[id],r=lots[s]')
 .replace('2*i.atr/i.close','2*i.atr/sig.get(i.bar)[s].close')
 .replace('signal:bar,kind:i.type[id]','signal:i.bar,kind:i.type[id]').replace('used[s]=bar;','used[s]=i.bar;');
 const {simulate}=await mod(sim);
 const before=fs.readFileSync(path.join(here,'wait-results.csv'),'utf8').trim().split(/\r?\n/).slice(1).map(t=>t.split(','));
 let checks2=0;
 for(const [name,lo,hi] of windows)for(const size of ['fixed','risk'])for(const [cost,delay] of [[1,1],[2,1],[1,3]])for(const mode of ['fixed','surge']){
  const {stat:a,trades}=simulate(mode,lo,hi,size,cost,delay);
  if(size==='fixed'){
   const old=before.find(r=>r[0]===name&&r[1]===mode&&r[2]===size&&+r[3]===cost&&+r[4]===delay);
   assert(old&&+old[8]===a.n&&+old[9]===a.w&&Math.abs(+old[13]-a.dd)<1e-6);
   assert(a.breach?old[20]:Math.abs(+old[11]-a.net)<1e-6);
   checks2++;
  }
  if(name==='jun-dec')console.log(name,size,cost,delay,mode,a.n,a.w,a.net,a.dd,a.breach?.at);
  sum.push([name,mode,size,cost,delay,cn(lo),cn(hi),a.due,a.n,a.w,a.wr,a.net,a.reb65,a.dd,a.low,a.fees,a.slip,a.funding,a.streak,a.firstDenied,a.breach?.at,a.minTake,a.tps,a.blocked,a.minHead]);
  for(const p of trades)deals.push([name,mode,size,cost,delay,cn(p.signal),p.s,p.d,p.kind,cn(p.in),cn(p.out),p.notional,p.entry,p.exit,p.net,p.fee,p.slip,p.funding,p.why,p.other,+!sig.get(p.signal)[p.s].code.A0,p.gross]);
 }
 assert.equal(checks2,66);write('twin-results.csv',csv(sum));write('twin-orders.csv',csv(deals));
 console.log('PASS twin',sum.length-1,checks2,deals.length-1);
}
await import(inline(main));
