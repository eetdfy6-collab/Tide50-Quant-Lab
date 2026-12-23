import fs from 'node:fs';
import assert from 'node:assert/strict';
import crypto from 'node:crypto';
import {fileURLToPath} from 'node:url';
import {createPaper} from '../../outputs/Tide50Cloud/okx.mjs';
import * as prod from '../../outputs/Tide50Cloud/engine.mjs';
import {derive,models} from '../../outputs/Tide50Cloud/rules.mjs';
const {H,FIVE,DAY,pairs}=prod;
const read=f=>fs.readFileSync(new URL(f,import.meta.url));
const load=f=>JSON.parse(read(f));
const write=(f,d)=>fs.writeFileSync(new URL(f,import.meta.url),JSON.stringify(d,null,2));
const manifest=load('../v3data/manifest.json');
const all=f=>Object.fromEntries(pairs.map((s,j)=>[s,f(s,j)]));
const data=all(s=>{
 const raw=read('../v3data/'+s+'.json');
 assert.equal(crypto.createHash('sha256').update(raw).digest('hex'),manifest.symbols[s].sha256);
 const {bars,funding}=JSON.parse(raw);
 assert.equal(bars.length,96*288);assert.equal(funding.length,288);
 bars.forEach(([t,o,h,l,c],j)=>assert(t===manifest.start+j*FIVE&&l>0&&h>=Math.max(o,c)&&l<=Math.min(o,c)));
 const hours=[];
 for(let i=0;i<bars.length;i+=12){const g=bars.slice(i,i+12);
  hours.push([g[0][0],g[0][1],Math.max(...g.map(x=>x[2])),Math.min(...g.map(x=>x[3])),g.at(-1)[4]]);
 }
 return {bars,hours,funding};
});
const rules=all((s,j)=>({minqty:[.0001,.001,.01,.01,1][j],maxqty:1e6,minimum:0,tick:[.1,.01,.01,.01,.0001][j],step:[.0001,.001,.01,.01,1][j]}));
// V2 used exactly the last 100 hourly candles. Its 336-row guard is relaxed only here.
const old=read('v2/engine.mjs').toString().replace('W=336','W=100');
const oldEngine=await import('data:text/javascript;base64,'+Buffer.from(old).toString('base64'));
const stressSrc=read('../../outputs/Tide50Cloud/engine.mjs').toString().replace('SL=.0006,F=.0005','SL=.0012,F=.001').replaceAll('./rules.mjs',new URL('../../outputs/Tide50Cloud/rules.mjs',import.meta.url).href);
const stress=await import('data:text/javascript;base64,'+Buffer.from(stressSrc).toString('base64'));
const variants=[{breakout:'reclaim',base:'confirm'},{breakout:'pullback',base:'squeeze'},{breakout:'washout',base:'reject'},{breakout:'band5',base:'band15'}];
const phase=process.argv[2]||'dev';
const selection=phase==='dev'?null:load('selection.json');
if(selection)assert.deepEqual(selection.chosen,models);
function segment(day){
 const start=manifest.start+day*DAY,end=start+15*DAY;
 const tests=[{engine:oldEngine,key:'old',choice:{breakout:'old5',base:'old15'}},
  ...(phase==='dev'?variants.map(choice=>({engine:prod,key:'dev',choice})):
  [{engine:prod,key:'chosen',choice:models},{engine:stress,key:'stress',choice:models}])];
 for(const v of tests){
  v.d=createPaper();Object.assign(v.d,{start,end,last:start-1,count:0,switchAt:start});
  v.fund=all(s=>data[s].funding.filter(x=>x[0]>=start&&x[0]<end).slice());
 }
 for(let j=day*288;j<(day+15)*288;j++){
  const t=manifest.start+j*FIVE,h=Math.floor(j/12);
  const five=all(s=>data[s].bars.slice(j-100,j)),hour=all(s=>data[s].hours.slice(h-100,h));
  const px=all(s=>({price:data[s].bars[j][1],ts:t,rate:0}));
  for(const v of tests){
   const {d,engine,choice,fund}=v;
   for(const s of pairs)while(fund[s].length&&fund[s][0][0]<=t)engine.settle(d,s,...fund[s].shift());
   const inds=all(s=>engine===oldEngine?engine.signals(five[s],hour[s]):derive(five[s],hour[s],choice));
   engine.advance(d,t,inds,px,rules);
  }
 }
 const result={};
 for(const {d,choice,engine,key,fund} of tests){
  for(const s of pairs){
   while(fund[s].length)engine.settle(d,s,...fund[s].shift());
   d.quotes[s].price=data[s].bars[(day+15)*288-1][4];
  }
  engine.finish(d,end,'窗口结束');
  for(const [k,a] of Object.entries(d.accounts)){
   assert(Math.abs(a.eq-50-a.ledger.reduce((sum,r)=>sum+(r[7]||0),0))<1e-7);
   const costs=a.ledger.reduce((n,r)=>n+Math.abs(r[3])*r[4]*engine.SL/(1+Math.sign(r[3])*(r[7]==null?1:-1)*engine.SL),0);
   const metric={n:a.closed,win:a.wins,pnl:a.eq-50,fees:a.fees,funding:a.funding,slip:costs,dd:a.dd};
   if(engine!==oldEngine){
    const byDay={};let count=0;
    for(const row of a.ledger){
     if(row[7]==null){
      count++;const date=Math.floor((row[0]+8*H)/DAY);
      byDay[date]=(byDay[date]||0)+1;assert(byDay[date]<=2);
     }else count--;
     assert(count<=1&&count>=0);
    }
   }
   result[(key==='stress'?'stress-':'')+choice[k]]=metric;
  }
 }
 return {start,end,result};
}
const seg=(phase==='dev'?[6,21,36]:[51,66,81]).map(segment);
const score=(list,k)=>{
 const n=list.reduce((v,r)=>v+r.result[k].n,0);
 if(n<30)return -Infinity;
 return list.reduce((v,r)=>v+r.result[k].pnl-25*r.result[k].dd,0)/n;
};
if(phase==='dev'){
 const chosen={};
 for(const k of ['breakout','base']){
  const options=variants.map(x=>x[k]).sort((a,b)=>score(seg,b)-score(seg,a));chosen[k]=options[0];
 }
 write('selection.json',{chosen,method:'min 30 trades across 3 x 15 days; rank by (total net U minus 25 x sum of max drawdown fractions)/n',seg});
 console.log('chosen',chosen);
}else write('holdout.json',{chosen:models,seg});
for(const r of seg) console.log(new Date(r.start+8*H).toISOString().slice(0,10),Object.entries(r.result).map(([k,v])=>[k,v.n,v.win,v.pnl.toFixed(4),(v.dd*100).toFixed(2)]));
