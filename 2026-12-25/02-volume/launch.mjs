// Matched launch dates, independent starts, no re-optimisation. Reuse frozen two-position experiment.
import {fileURLToPath,pathToFileURL} from 'node:url';
import fs from 'node:fs';import path from 'node:path';
const home=path.dirname(fileURLToPath(import.meta.url));
const asUri=s=>'data:text/javascript;base64,'+Buffer.from(s).toString('base64');
const harness=fs.readFileSync(path.join(home,'twopos.mjs'),'utf8').split('await import(inline(main));')[0].replace("fileURLToPath(import.meta.url)","fileURLToPath('"+pathToFileURL(path.join(home,'twopos.mjs')).href+"')");
const {main}=await import(asUri(harness+'\nexport {main};'));
async function roll(){
 const summary=[['version','size','cost','start','end','closed','wins','net','eq','eq60','eq65','dd','low','firstDenied','riskStop','fees','tp','minTP','maxLossStreak']];
 const oldRows=new Map(read('launch.csv').trim().split(/\r?\n/).slice(1).map(line=>{const r=line.split(',');return [r.slice(0,4).join(':'),r]}));
 let comparisons=0;
 for(const mode of ['fixed','surge'])for(const size of ['risk','fixed'])for(const cost of [1,2]){
  let n=0;
  for(let lo=begin0;lo+31*DAY<=cut;lo+=DAY){
   const hi=lo+31*DAY;
   const {stat:a}=simulate(mode,lo,hi,size,cost,1);
   const amt=r=>a.breach?'':100+a.net+r*a.fees;
   if(mode==='fixed'){
    const key=['C1',size==='risk'?'risk2':'fixed',cost,a.lo].join(':');
    const r=oldRows.get(key);
    assert(r&&+r[5]===a.n&&+r[6]===a.w&&Math.abs(+r[11]-a.dd)<1e-5,key);
    assert(a.breach?!!r[17]:Math.abs(+r[7]-amt(0))<1e-5,key);
    comparisons++;
   }
   summary.push([mode,size,cost,a.lo,a.hi,a.n,a.w,a.net,amt(0),amt(.60),amt(.65),a.dd,a.low,a.firstDenied,a.breach?.at,a.fees,a.tps,a.minTake,a.streak]);n++;
  }
  console.log('windows',mode,size,cost,n);assert.equal(n,175);
 }
 assert.equal(comparisons,700);
 write('rolling-new.csv',csv(summary));
 console.log('PASS launch',summary.length-1,'controls',comparisons)
}
await import(asUri(main.split('const before=fs.readFileSync')[0]+'\n'+roll.toString().split('\n').slice(1,-1).join('\n')));
