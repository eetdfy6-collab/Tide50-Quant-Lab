// Offline monthly launch risk. Requires 2026 historical data and the original local wait/sim scripts.
import {base,from,to,DAY,cn} from './data.mjs';
import fs from 'node:fs';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
const src=fs.readFileSync(path.join(base,'wait.mjs'),'utf8').split("let root=src('run.mjs');")[0].replaceAll("from './data.mjs'","from '"+pathToFileURL(path.join(base,'data.mjs')).href+"'")+"\nexport const {simulate}=await import(asUrl(e));";
const {simulate}=await import('data:text/javascript;base64,'+Buffer.from(src).toString('base64'));
const lines=[['strategy','mode','cost','start','end','n','wins','eq','eq60','eq65','low','dd_pct','fee','slip','funding','tp','minTP','breach','firstDenied','maxStreak','wins65'].join(',')];
const n=v=>typeof v==='number'?Number(v.toFixed(7)):v??'';
for (const id of ['C0','C1','C3'])for(const mode of ['fixed','risk'])for(const cost of [1,2]){
 let num=0;
 for(let begin=from;begin+31*DAY<=to;begin+=DAY){
  const {stat:a,trades}=simulate(id,begin,begin+31*DAY,mode,cost,1);
  const end=r=>a.breach?'':100+a.net+a.fees*r;
  if(!a.breach)assert(Math.abs(end(.65)-100-a.reb65)<1e-6);
  const wins65=trades.filter(p=>p.net+p.fee*.65>0).length;
  lines.push([id,mode,cost,a.lo,a.hi,a.n,a.w,end(0),end(.6),end(.65),a.low,a.dd,a.fees,a.slip,a.funding,a.tps,a.minTake,a.breach?.at,a.firstDenied,a.streak,wins65].map(n).join(','));
  num++;
 }
 assert.equal(num,145);
 console.log(id,mode,cost,num);
}
const f=path.join(base,'rolling.csv'),csv='\ufeff'+lines.join('\r\n')+'\r\n';
if(process.argv.includes('--save')&&!fs.existsSync(f))fs.writeFileSync(f,csv,{flag:'wx'});
assert.equal(fs.readFileSync(f,'utf8'),csv);
console.log('PASS rolling',lines.length-1);
