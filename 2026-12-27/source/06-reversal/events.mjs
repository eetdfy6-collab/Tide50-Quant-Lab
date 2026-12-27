// Descriptive, not a strategy. All failed signals, no hour filter, one-hour return fixed before measurement.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {M,H,x,cn} from './lab/src/inputs.mjs';
const dt=s=>Date.parse(s.replace(' ','T')+':00+08:00');
const z=JSON.parse(fs.readFileSync('out/reverse-main.json'));
const data=[];
for(const g of z.gates.filter(a=>a.g==='dev'||a.g==='check')){
 const t=dt(g.confirm)+M,s=g.s,d=g.d,end=t+H;
 assert(t-dt(g.retest)===16*M&&d*(g.confirmed-g.edge)>=0);
 if(end>=dt(g.end)){data.push({...g,excluded:true});continue}
 const book=x[s],raw=book.tick.get(t)[1],exit=book.tick.get(end)[1];
 const gross=d*(exit/raw-1)*10000;
 const fund=book.f.filter(([u])=>u>t&&u<=end).reduce((p,[u,f])=>p-d*f*book.m.get(u-M)[4]/raw*1e4,0);
 const cost=m=>{const ent=raw*(1+d*.0006*m),out=exit*(1-d*.0006*m);return 1e4*(d*(out-ent)-.0005*m*(ent+out))/raw+fund};
 data.push({...g,observed:cn(t),exit:cn(end),raw,close:exit,grossBP:gross,fundBP:fund,netBP:cost(1),stressBP:cost(2)});
}
const path='out/events.json',raw=JSON.stringify(data);
if(!fs.existsSync(path)&&process.argv.includes('--save'))fs.writeFileSync(path,raw,{flag:'wx'});
assert(fs.readFileSync(path,'utf8')===raw);
console.log('PASS event diagnostic',data.length,'available',data.filter(a=>!a.excluded).length);
