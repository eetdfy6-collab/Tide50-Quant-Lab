// Keep the same thresholds, two positions and both independently rounded books.
import path from 'node:path';
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {fileURLToPath,pathToFileURL} from 'node:url';
const dir=path.dirname(fileURLToPath(import.meta.url));
const src=fs.readFileSync(path.join(dir,'leverage.mjs'),'utf8');
const inline=s=>'data:text/javascript;base64,'+Buffer.from(s).toString('base64');
const setup=src.split('async function replay(){')[0].replace('fileURLToPath(import.meta.url)','fileURLToPath("'+pathToFileURL(path.join(dir,'leverage.mjs')).href+'")');
const {main,root}=await import(inline(setup+'\nexport {main,root};'));
const init=main.split('const {simulate}=await mod(sim);')[0];
const pre=src.split('async function replay(){')[1].split(' const cases=')[0].replace('OUTPUT_FOLDER',JSON.stringify(dir));
process.argv=[process.argv[0],process.argv[1],path.join(root,'bundle'),...process.argv.slice(2).filter(z=>z.startsWith('--'))];
async function roll(){
 const summary=[['leverage','start','end','trades','wins','winPct','balance','rebate60','rebate65','drawdownPct','low','riskInterruption','tp','minTake']];
 for(const lev of [30,100]){
  let n=0;
  for(let t=begin0;t+15*DAY<=cut;t+=DAY){
   const {stat:a,trades}=run('surge',t,t+15*DAY,'fixed',1,1,lev,5,6,true);
   const balance=r=>a.breach?'':100+a.net+a.fees*r;
   if(!a.breach)check(trades.reduce((s,v)=>s+v.net,100),balance(0));
   for(const v of trades)assert(v.margin<=v.equityBefore*.05+1e-7&&v.in>=t&&v.out<=t+15*DAY);
   summary.push([lev,a.lo,a.hi,a.n,a.w,a.wr,balance(0),balance(.60),balance(.65),a.dd,a.low,a.breach?.at,a.tps,a.minTake]);n++;
  }
  console.log('15 days',lev,n);
  assert.equal(n,191);
 }
 const f=path.join(outdir,'windows.csv'),s=csv(summary);
 if(process.argv.includes('--save')&&!fs.existsSync(f))fs.writeFileSync(f,s,{flag:'wx'});
 assert.equal(digest(fs.readFileSync(f)),digest(s));
 console.log('PASS windows',summary.length-1);
}
await import(inline(init+'\n'+pre+'\n'+roll.toString()+'\nawait roll();'));
