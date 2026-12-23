// Node.js offline. Run locally, pass the absolute path to study as argv[2].
import assert from 'node:assert/strict';
import fs from 'node:fs';import {pathToFileURL} from 'node:url';
import {fileURLToPath} from "node:url";
const root=fileURLToPath(new URL(".",import.meta.url)),study=process.argv[2],file=(d,n)=>pathToFileURL(d+'/'+n);
const {derive,SPAN}=await import(file(root,'rules.mjs'));
const {createPaper}=await import(file(root,'engine.mjs'));
let orig=fs.readFileSync(file(root,'engine.mjs'),'utf8').replaceAll('./rules.mjs',file(root,'rules.mjs').href);
const code=s=>import('data:text/javascript;base64,'+Buffer.from(s).toString('base64'));
function replace(s,a,b){assert.equal(s.split(a).length,2,a);return s.replace(a,b)}
const take="if((px-p.take)*d>=0)return '止盈';";
const newTake="if((px-p.take)*d>=0){const fill=px*(1-d*SL);const net=p.qty*(fill-p.entry)-p.fee-Math.abs(p.qty)*fill*F+p.fund;if(net>=4)return '止盈';}";
const floor=replace(orig,take,newTake),half=replace(floor,'*d>=p.dist){','*d>=.5*p.dist){');
const rulesSrc=fs.readFileSync(file(root,'rules.mjs'),'utf8');
const alt=(await code(replace(rulesSrc,'const breakout=(prev','const normal=(prev').replace("if(!breakout&&!pullback)", "const fastEdge=trend>0?Math.max(...rows.slice(-21,-1).map(r=>r[2])):Math.min(...rows.slice(-21,-1).map(r=>r[3]));const fast=trend*(close-fastEdge)>0&&trend*(close-fastEdge)<=1.5*atr&&trend*(prev[4]-edge)<=0; const breakout=normal||fast; if(fast)info.edge=fastEdge; if(!breakout&&!pullback)"))).derive;
const loose=(await code(replace(rulesSrc,'SHORT_VOLUME=3','SHORT_VOLUME=1.5'))).derive;
const back=(await code(replace(rulesSrc,'const pullback=touch','const origPull=touch').replace('if(!breakout&&!pullback)',"const level3=trend>0?Math.max(...hour.slice(-4,-1).map(r=>r[2])):Math.min(...hour.slice(-4,-1).map(r=>r[3]));const rec=trend*(last[1]-level3)>0&&trend*(last[trend>0?3:2]-level3)<=0&&trend*(close-last[1])>0;const pullback=origPull||rec;if(!breakout&&!pullback)").replace('info.edge=pivot','info.edge=origPull?pivot:level3'))).derive;
process.chdir(study);
const {map,pairs,market,bars,rules,end,H,DAY,M,FIVE}=await import(file(study,'common.mjs'));
const x=map(s=>market(s,false));
for(const s of pairs){
 const tail=market(s,true);
 for(const k of ['five','hour','m','v'])for(const [t,r] of tail[k])if(t>=end)x[s][k].set(t,r);
}
const lo=end-60*DAY,hi=end+5*DAY,results=[],pool=[],rates=new Map(),variants=[];

function extras(p,rows,hrs){
 const reject={...p,side:0},out={R:reject,B:reject,T:reject};
 const {trend,atr,close,volumeRatio}=p,r=rows.at(-1);
 if(atr/close<.0033||atr/close>.015||r[2]-r[3]>3*atr||volumeRatio==null||volumeRatio<1.5)return out;
 const ma=[];for(const h of hrs)ma.push(!ma.length?h[4]:ma.at(-1)+(h[4]-ma.at(-1))*2/21);
 const band=rows.slice(-21,-1),high=Math.max(...band.map(a=>a[2])),low=Math.min(...band.map(a=>a[3])),mid=(r[2]+r[3])/2;
 const z=rows.slice(-5,-1),top=Math.max(...z.map(a=>a[2])),bottom=Math.min(...z.map(a=>a[3]));
 for(const dir of [-1,1]){
  if(trend*dir<0)continue;
  const record=(key,edge)=>out[key]={...p,side:dir,entryType:key,setup:key,edge};
  const edge=dir>0?high:low;
  if(dir*(close-r[1])>0&&dir*(close-mid)>0&&!(r[2]>high&&r[3]<low)&&(dir>0?r[3]<low&&close>low:r[2]>high&&close<high))record('R',dir>0?low:high);
  if(dir*(hrs.at(-1)[4]-ma.at(-1))<=0||dir*(ma.at(-1)-ma.at(-4))<=0)continue;
  if(dir*(close-edge)>0&&dir*(close-edge)<=1.5*atr)record('B',edge);
  if(top>=ma.at(-1)&&bottom<=ma.at(-1)&&dir*(close-r[1])>0&&(dir>0?close>top:close<bottom))record('T',dir>0?top:bottom);
 }
 return out;
}

const modes=['P','F','E','L','V','M','W','R','B','T'];
for(const s of pairs){
 for(const [t,r] of x[s].f)if(t>=lo&&t<hi){if(!rates.has(t))rates.set(t,[]);rates.get(t).push([s,t,r,x[s].hour.get(t-H)[4]])}
}
for(const cost of [1,2]){
 const adapt=s=>code(cost===1?s:replace(s,'SL=.0006,F=.0005','SL=.0012,F=.001'));
 const engines=await Promise.all([orig,floor,half].map(adapt));
 for(const capital of [100,50])for(const id of modes)for(const delay of cost===1?[0,1]:[0]){
  const d=createPaper(capital);Object.assign(d,{switchAt:lo,start:lo,last:lo-1,end:hi});
  d.latest=map(s=>{const [t,rate]=x[s].f.findLast(z=>z[0]<lo);return {t,rate}});
  variants.push({id,cost,delay,d,g:engines[id==='P'?0:id==='M'?2:1],ex:[0,0,0]});
 }
}
let signal;
for(let t=lo;t<hi;t+=M){
 const px=map(s=>x[s].m.get(t)[1]);assert(Object.values(px).every(a=>a>0));
 if(t%SPAN===0){
  const by=map(s=>{
   const b=x[s],h=Math.floor(t/H)*H;
   const vols=Array.from({length:21},(_,n)=>{const a=t-(21-n)*SPAN;return [a,[0,1,2].reduce((sum,i)=>sum+b.v.get(a+i*FIVE)[5],0)]});
   const rows=bars(b,t,SPAN,32),hrs=Array.from({length:100},(_,i)=>b.hour.get(h-(100-i)*H));
   const band=hrs.slice(-24),range=(Math.max(...band.map(r=>r[2]))-Math.min(...band.map(r=>r[3])))/hrs.at(-1)[4];
   const p=derive(rows,hrs,vols);
   return {...extras(p,rows,hrs),P:p,F:p,M:p,L:loose(rows,hrs,vols),E:alt(rows,hrs,vols),V:range>=.03?p:{...p,side:0},W:back(rows,hrs,vols)};
  });
  signal=Object.fromEntries(modes.map(id=>[id,map(s=>by[s][id])]));
 }
 for(const v of variants){
  const {d,g}=v;
  for(const args of rates.get(t)||[]){g.settle(d,...args);d.latest[args[0]]={t:args[1],rate:args[2]}}
  g.cycle(d,t,signal[v.id],px,rules,t%SPAN>=v.delay*M);
  const a=d.accounts.shared,held=Object.values(a.positions);
  if(held.length){
   v.ex[0]++;v.ex[2]=Math.max(v.ex[2],held.length);
   if(held.some(y=>y.qty>0)&&held.some(y=>y.qty<0))v.ex[1]++;
   assert(held.length<=5);
   assert(Math.abs(a.eq-a.cash-Object.entries(a.positions).reduce((n,[s,o])=>n+o.qty*(px[s]-o.entry),0))<1e-7)
  }
 }
 if((t-lo)%(15*DAY)===0)console.log('day',(t-lo)/DAY);
}
for(const {id,cost,delay,d,g,ex} of variants){
 d.last=hi-M; d.quotes=map(s=>({price:x[s].m.get(hi-M)[4]}));g.finish(d,hi,'end');
 for(const [k,a] of Object.entries(d.accounts)){
  const trades=[],pending={};
  for(const [t,s,op,q,px,fee,fund,net,why] of a.ledger){
   assert.equal(Math.sign(q),op.endsWith('多')?1:-1);
   if(net===null){assert(!pending[s]);assert(Math.abs(q*px-150*Math.sign(q))<1e-6);pending[s]={start:t,entry:px,fee,q};continue}
   const o=pending[s];assert(o&&o.start<t&&o.q===q);delete pending[s];
   assert(Math.abs(q*(px-o.entry)-o.fee-fee+fund-net)<1e-7);
   if(id!=='P'&&why==='止盈')assert(net>=4);
   trades.push({s,side:q>0?'long':'short',start:o.start,end:t,net,why,fee:o.fee+fee,fund,entry:o.entry,exit:px});
  }
  assert(!Object.keys(pending).length&&trades.length===a.closed&&a.ledger.filter(r=>r[7]===null).length===a.closed);
  assert(a.wins===trades.filter(r=>r.net>0).length);
  assert(Math.abs(a.eq-d.capital-trades.reduce((m,z)=>m+z.net,0))<1e-7);
  results.push({id,cost,delay,k,eq:a.eq,closed:a.closed,w:a.wins,dd:a.dd,capital:d.capital,peak:ex[2],mixed:ex[1],ex:ex[0]/((hi-lo)/M),trades});
 }
}
fs.writeFileSync(new URL('./shared.json',import.meta.url),JSON.stringify({lo,hi,results,pool}));
console.log('OK',results.length,'scenarios with reconciled ledger, correct direction, size, wins and verified profit floor');
