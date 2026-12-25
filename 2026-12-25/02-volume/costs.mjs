// Fee sensitivity for the revised two-position candidate. One change at a time.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import path from 'node:path';
import {pathToFileURL,fileURLToPath} from 'node:url';
const home=path.dirname(fileURLToPath(import.meta.url));
const inline=s=>'data:text/javascript;base64,'+Buffer.from(s).toString('base64');
const bootstrap=fs.readFileSync(path.join(home,'twopos.mjs'),'utf8').split('await import(inline(main));')[0].replace('fileURLToPath(import.meta.url)','fileURLToPath("'+pathToFileURL(path.join(home,'twopos.mjs')).href+'")');
const {main}=await import(inline(bootstrap+'\nexport {main};'));
async function testCosts(){
 const source=fs.readFileSync(path.join(here,'twin-results.csv'),'utf8');
 const old=source.trim().split(/\r?\n/).slice(1).map(line=>line.split(','));
 let n=0;
 const out=[['start','end','period','gate','size','fee_bp','slip_bp','trades','wins','wr','end0','end60','end65','maxdd','low','stopped','minTP','fee','slip','funding','maxloss','denied','maxMonth']];
 for(const [fee,slip] of [[5,6],[6,6],[6,12],[10,12]]){
  const adjusted=sim.replace('fee=.0005*cost,sl=.0006*cost','fee='+fee+'/10000,sl='+slip+'/10000');
  assert(sim!==adjusted);
  const replay=(await mod(adjusted)).simulate;
  for(const [name,lo,hi] of windows.filter(a=>['jun-dec','jun-nov','12'].includes(a[0])))for(const size of ['fixed','risk'])for(const gate of ['fixed','surge']){
   const {stat:a,trades}=replay(gate,lo,hi,size,1,1);
   if(fee===5||fee===10){
    const z=old.find(r=>r[0]===name&&r[1]===gate&&r[2]===size&&+r[3]===fee/5&&r[4]==='1');
    assert(+z[8]===a.n && +z[9]===a.w&&Math.abs(+z[13]-a.dd)<1e-6);
    assert(a.breach?!!z[20]:Math.abs(+z[11]-a.net)<1e-6);n++;
   }
   const cnt={};
   for(const p of trades){
    const k=cn(p.in).slice(0,7);
    cnt[k]=(cnt[k]||0)+1;
    assert(Math.abs(p.net-(p.gross-p.fee-p.slip+p.funding))<1e-6 && (p.why!=='TP'||p.net>=4));
   }
   const value=r=>a.breach?null:100+a.net+a.fees*r;
   out.push([a.lo,a.hi,name,gate,size,fee,slip,a.n,a.w,a.wr,value(0),value(.6),value(.65),a.dd,a.low,a.breach?.at,a.minTake,a.fees,a.slip,a.funding,a.streak,a.firstDenied,Math.max(0,...Object.values(cnt))]);
   if(name==='jun-dec'&&gate==='surge')console.log(size,fee,slip,a.n,value(0),value(.65),a.dd);
  }
 }
 assert.equal(n,24);
 write('cost-study.csv',csv(out));console.log('PASS cost',out.length-1,'controls',n);
}
let init=main.split("const {simulate}=await mod(sim);")[0];
await import(inline(init+'\n'+testCosts.toString()+'\nawait testCosts();'));
