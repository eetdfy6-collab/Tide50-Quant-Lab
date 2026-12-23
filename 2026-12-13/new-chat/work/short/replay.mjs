import * as old from './v1-engine.mjs';
import * as cur from '../../outputs/Tide50Cloud/engine.mjs';
import {readFileSync,writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const file=f=>JSON.parse(readFileSync(new URL(f,import.meta.url)));
const all=fn=>Object.fromEntries(cur.pairs.map((s,j)=>[s,fn(s,j)]));
const prefix=process.argv[2]||'';const data=all(s=>file(prefix+s+'.json'));
const rules=all((s,j)=>({minqty:[.0001,.001,.01,.01,1][j],maxqty:1e6,minimum:0,tick:[.1,.01,.01,.01,.0001][j],step:[.0001,.001,.01,.01,1][j]}));
const start=data.BTCUSDT['5m'][100][0],end=data.BTCUSDT['5m'].at(-1)[0]+cur.FIVE;
const run=engine=>{
 const d=structuredClone(file('v1-snapshot.json').state);
 Object.assign(d,{start,end:end+1000,last:start-1,events:[],gaps:[],count:0});
 for(const a of Object.values(d.accounts)){a.curve=[];assert(!a.ledger.length)}
 let inds;
 for(let j=0;j<2016;j++){
  const t=start+j*cur.FIVE;
  const price=all(s=>({price:data[s]['5m'][100+j][1],rate:0,ts:t}));
  const hour=all(s=>data[s]['1h'].slice(Math.floor(j/12),336+Math.floor(j/12)));
  if(engine===cur)inds=all(s=>cur.signals(data[s]['5m'].slice(j,j+100),hour[s]));
  else if(j%12===0)inds=all(s=>old.signal(hour[s]));
  engine.advance(d,t,inds,price,rules);
 }
 engine.finish(d,end,'回放结束');
 return Object.entries(d.accounts).map(([k,a])=>{
  assert(Math.abs(a.eq-50-a.ledger.reduce((sum,r)=>sum+(r[7]||0),0))<1e-7);
  const opens=a.ledger.filter(r=>r[7]===null);
  const byday={};
  for(const [t] of opens){let day=Math.floor((t+8*cur.H)/cur.DAY);byday[day]=(byday[day]||0)+1}
  if(engine===cur)assert(Math.max(...Object.values(byday))<=(k==='base'?4:5));
  return {name:engine.names[k],trades:a.closed,profit:+(a.eq-50).toFixed(4),fees:+a.fees.toFixed(4),slippage:+a.ledger.reduce((v,r)=>v+Math.abs(r[3])*r[4]*cur.SL,0).toFixed(4),wins:a.wins,ddPct:+(100*a.dd).toFixed(3),long:opens.filter(r=>r[3]>0).length,short:opens.filter(r=>r[3]<0).length};
 });
};
const result={start,end,old:run(old),intraday:run(cur)};
console.log(result);
writeFileSync(new URL('./'+prefix+'replay.json',import.meta.url),JSON.stringify(result,null,2));
