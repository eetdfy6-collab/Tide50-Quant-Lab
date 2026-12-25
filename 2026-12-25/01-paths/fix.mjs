// Preserve the initial experiment. Change only the window for B2/B4 and the two dependent strategies.
import path from 'node:path';
import {base,verified} from './data.mjs';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
const read=n=>verified(path.join(base,n),n);
const url=n=>pathToFileURL(path.join(base,n)).href;
const inline=s=>'data:text/javascript;base64,'+Buffer.from(s).toString('base64');
const resolve=s=>s.replaceAll('./data.mjs',url('data.mjs'));
function swap(s,u,v){assert.equal(s.split(u).length,2);return s.replace(u,v)}
read('fix.mjs');
let code=resolve(read('signals.mjs'));
function frozen(){
   // Only hours complete before the signal candle starts.
   const edgeTime=Math.floor((t-Q)/H)*H;
   const before=Array.from({length:24},(_,i)=>b.hour.get(edgeTime-(24-i)*H));
   assert(before[23][0]+H<=t-Q);
   const back=before.slice(0,12),front=before.slice(12);
   const br=across(hi(before),lo(before));
}
code=swap(code,'   const br=across(a.h24,a.l24);',frozen.toString().split('\n').slice(1,-1).join('\n'));
code=swap(code,"if(a.h12-a.l12<a.range*2/3&&v>=1.5)put('B4',across(a.h12,a.l12)","if(hi(front)-lo(front)<(hi(back)-lo(back))*2/3&&v>=1.5)put('B4',across(hi(front),lo(front))");
const signalURL=inline(code);
const sim=inline(resolve(read('sim.mjs')).replaceAll('./signals.mjs',signalURL));
let root=resolve(read('run.mjs')).replaceAll('./signals.mjs',signalURL).replaceAll('./sim.mjs',sim);
root=swap(root,"const label=blind?'june':'history';","const label=blind?'fixjune':'fixhistory';");
await import(inline(root));
