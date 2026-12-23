import fs from 'node:fs';
import crypto from 'node:crypto';
import assert from 'node:assert/strict';
import {createPaper} from '../../../outputs/Tide50Cloud/okx.mjs';
import {derive,RUN} from '../../../outputs/Tide50Cloud/rules.mjs';
import {advance,pairs,settle,finish,H,DAY,M,FIVE} from '../../../outputs/Tide50Cloud/engine.mjs';
const prior=process.argv[2]==='prior',root=prior?'./independent/':'../../v3data/',step=prior?M:FIVE;
const read=f=>fs.readFileSync(new URL(root+f,import.meta.url));
const manifest=JSON.parse(read('manifest.json'));
const all=f=>Object.fromEntries(pairs.map((s,j)=>[s,f(s,j)]));
function roll(b,n){
 const out=[];
 for(let i=0;i<b.length;i+=n){
  const r=b.slice(i,i+n);out.push([r[0][0],r[0][1],Math.max(...r.map(x=>x[2])),Math.min(...r.map(x=>x[3])),r.at(-1)[4]]);
 }
 return out;
}
const data=all(s=>{
 const a=read(s+'.json');
 assert.equal(crypto.createHash('sha256').update(a).digest('hex'),manifest.symbols[s].sha256);
 const {bars,funding}=JSON.parse(a);
 bars.forEach(([t,o,h,l,c],i)=>assert(t===manifest.start+i*step&&l>0&&h>=Math.max(o,c)&&l<=Math.min(o,c)));
 return {bars,funding,five:roll(bars,FIVE/step),hours:roll(bars,H/step)};
});
const rules=all((s,j)=>({minqty:[.0001,.001,.01,.01,1][j],maxqty:1e6,minimum:0,tick:[.1,.01,.01,.01,.0001][j]}));
const models=process.argv.slice(3);
function run(day){
 const start=manifest.start+day*DAY,end=start+15*DAY;
 const tests=models.map(model=>{
  const d=createPaper();Object.assign(d,{version:RUN,start,end,last:start-1,count:0,switchAt:start});
  return {model,d,a:d.accounts.breakout,fund:all(s=>data[s].funding.filter(x=>x[0]>=start&&x[0]<end))};
 });
 for(let j=day*DAY/step;j<(day+15)*DAY/step;j++){
  const t=manifest.start+j*step,h=Math.floor(j*step/H),idx=j*step/FIVE,px=all(s=>data[s].bars[j][1]);
  const signal=Number.isInteger(idx);
  const bars=signal?all(s=>[data[s].five.slice(idx-100,idx),data[s].hours.slice(h-100,h)]):null;
  for(const v of tests){
   const {a,model,d,fund}=v;
   for(const s of pairs)while(fund[s].length&&fund[s][0][0]<=t)settle(d,s,...fund[s].shift());
   if(signal)v.inds=all(s=>derive(...bars[s]));
   advance(d,t,v.inds,all(s=>({price:px[s],ts:t,rate:0})),rules);
   d.last=t;
  }
 }
 const results={};
 for(const {a,d,model,fund} of tests){
  for(const s of pairs){while(fund[s].length)settle(d,s,...fund[s].shift());d.quotes[s]={price:data[s].bars[(day+15)*DAY/step-1][4]};}
  finish(d,end,'结束');
  assert(Math.abs(a.eq-50-a.ledger.reduce((n,r)=>n+(r[7]||0),0))<1e-7);
  results[model]={n:a.closed,win:a.wins,pnl:a.eq-50,dd:a.dd*100,fees:a.fees,funding:a.funding,slip:a.ledger.reduce((n,r)=>n+Math.abs(r[3])*r[4]*.0006/(1+Math.sign(r[3])*(r[7]==null?1:-1)*.0006),0)};
 }
 return {start,end,results};
}
const seg=(prior?[15,30,45,60,75,90,105]:[6,21,36,51,66,81]).map(run);
const ref=JSON.parse(fs.readFileSync(new URL('./independent-results.json',import.meta.url)));
for(let j=0;j<seg.length;j++){
 const a=seg[j].results['edge-drive'],b=ref[j].results['edge-drive'];
 assert.equal(a.n,b.n);assert.equal(a.win,b.win);assert(Math.abs(a.pnl-b.pnl)<1e-8);assert(Math.abs(a.dd-b.dd)<1e-8);
}
console.log('Production engine + full signals validated on 105 days, matches counts, wins, net and drawdowns in all seven windows.');
