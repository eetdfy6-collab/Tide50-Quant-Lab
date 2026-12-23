// Node.js offline. Run locally, pass the absolute path to study as argv[2].
import assert from 'node:assert/strict';
import fs from 'node:fs';import {pathToFileURL} from 'node:url';
import {fileURLToPath} from "node:url";
const root=fileURLToPath(new URL("../",import.meta.url)),study=process.argv[2],file=(d,n)=>pathToFileURL(d+'/'+n);
const {derive,SPAN}=await import(file(root,'rules.mjs'));
const {createPaper}=await import(file(root,'engine.mjs'));
let orig=fs.readFileSync(file(root,'engine.mjs'),'utf8').replaceAll('./rules.mjs',file(root,'rules.mjs').href);
const code=s=>import('data:text/javascript;base64,'+Buffer.from(s).toString('base64'));
function replace(s,a,b){assert.equal(s.split(a).length,2,a);return s.replace(a,b)}
const take="if((px-p.take)*d>=0)return '止盈';";
const newTake="if((px-p.take)*d>=0){const fill=px*(1-d*SL);const net=p.qty*(fill-p.entry)-p.fee-Math.abs(p.qty)*fill*F+p.fund;if(net>=4)return '止盈';}";
const floor=replace(orig,take,newTake);
const controls=replace(floor,'if(!block){',`if(!block){
    if(d.cfg==='C' && held.filter(v=>v.qty*side>0).length>=2)continue;
    if(d.cfg.startsWith('FX') && d.barUsed[side]===i.bar)continue;
    d.barUsed[side]=i.bar;`);
process.chdir(study);
const {map,pairs,market,bars,rules,end,H,DAY,M,FIVE}=await import(file(study,'common.mjs'));
const x=map(s=>market(s,false));
for(const s of pairs){
 const tail=market(s,true);
 for(const k of ['five','hour','m','v'])for(const [t,r] of tail[k])if(t>=end)x[s][k].set(t,r);
}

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

const here=fileURLToPath(new URL(".",import.meta.url));
const local=f=>JSON.parse(fs.readFileSync(here+f,'utf8'));
const stage=process.argv[3]||'history',cut=end+5*DAY,tailEnd=cut+130*H;
const lo=stage==='check'?end-60*DAY:stage==='recent'?cut:end-54*DAY,hi=stage==='recent'?tailEnd:cut;
const results=[],rates=new Map(),variants=[],meta=new Map();
function aggregate(m,t,n,span){
 const set=Array.from({length:n},(_,i)=>m.get(t+i*span));
 assert(set.every((r,i)=>r&&r[0]===t+i*span));
 return [t,set[0][1],Math.max(...set.map(q=>q[2])),Math.min(...set.map(q=>q[3])),set.at(-1)[4]];
}
for(const s of pairs){
 const b=x[s],sym=s.slice(0,-4);
 const get=k=>local('data/'+sym+'-'+k+'.json');
 for(const [k,old] of [['oi','oih'],['flow','flowh']]){
  for(const r of get(k))if(r[0]>=end)b[old].set(r[0],r);
 }
 const ratesEx=get('f');b.f=b.f.filter(r=>r[0]<cut).concat(ratesEx.filter(r=>r[0]>=cut));
 assert(b.f.every(([t,r],j)=>Number.isFinite(r)&&(!j||t>b.f[j-1][0]&&t-b.f[j-1][0]<=8*H)));
 for(const k of ['m','v'])for(const r of get(k))b[k].set(r[0],r);
 for(let t=cut;t<tailEnd;t+=FIVE)b.five.set(t,aggregate(b.m,t,5,M));
 for(let t=cut;t<tailEnd;t+=H)b.hour.set(t,aggregate(b.m,t,60,M));
 assert(b.f.at(-1)[0]>=tailEnd-8*H);
}
function adx(hrs){
 let up=0,down=0,range=0,avg=0;
 for(let j=1;j<hrs.length;j++){
  const a=hrs[j],b=hrs[j-1],u=a[2]-b[2],v=b[3]-a[3];
  const k=j<=14?1:13/14;
  up=up*k+(u>0&&u>v?u:0);down=down*k+(v>0&&v>u?v:0);
  range=range*k+Math.max(a[2],b[4])-Math.min(a[3],b[4]);
  if(j>=14){
   const dx=up+down?100*Math.abs(up-down)/(up+down):0;
   avg=j<=27?avg+dx/14:(avg*13+dx)/14;
  }
 }
 return avg;
}
function context(s,h){
 const b=x[s],hrs=Array.from({length:100},(_,i)=>b.hour.get(h-(100-i)*H));
 const window=hrs.slice(-24),last=hrs.at(-1)[4],amp=(Math.max(...window.map(r=>r[2]))-Math.min(...window.map(r=>r[3])))/last;
 const fourEnd=Math.floor(h/(4*H))*4*H;
 const closes=Array.from({length:24},(_,j)=>b.hour.get(fourEnd-((23-j)*4+1)*H)[4]);
 const ema=[closes[0]];for(const c of closes.slice(1))ema.push(ema.at(-1)+(c-ema.at(-1))*2/13);
 const dir=Math.sign(closes.at(-1)-ema.at(-1))===Math.sign(ema.at(-1)-ema.at(-2))?Math.sign(ema.at(-1)-ema.at(-2)):0;
 const strength=adx(hrs),regime=amp<.03?'quiet':strength>=25&&dir?(dir>0?'up':'down'):'range';
 const ts=h-2*H,flow=b.flowh.get(ts),oi=b.oih.get(ts),old=b.oih.get(ts-H);
 if(stage!=='check')assert(flow&&oi&&old&&old[1]>0&&flow[1]+flow[2]>0,'missing side data '+s+' '+new Date(ts).toISOString());
 const vol=Array.from({length:12},(_,i)=>b.v.get(ts+i*FIVE)[5]).reduce((m,n)=>m+n,0);
 return {hrs,amp,dir,strength,regime,change:last/hrs.at(-25)[4]-1,flow:flow?(flow[2]-flow[1])/(flow[1]+flow[2]):null,oi:oi&&old?oi[1]/old[1]-1:null,good:!!flow&&Math.abs((flow[1]+flow[2])/vol-1)<=.01};
}
const modes=['G','FX','FXG'];

for(const s of pairs){
 for(const [t,r] of x[s].f)if(t>=lo&&t<hi){if(!rates.has(t))rates.set(t,[]);rates.get(t).push([s,t,r,x[s].hour.get(t-H)[4]])}
}
for(const cost of [1,2]){
 const adapt=s=>code(cost===1?s:replace(s,'SL=.0006,F=.0005','SL=.0012,F=.001'));
 const adjusted=replace(controls, 'const stop=step(p.entry*(1+d*.0025),r.tick,d>0);',`
   const flat=(p.qty*p.entry+p.fee-p.fund)/((p.qty-Math.abs(p.qty)*F)*(1-d*SL));
   const extra=(flat/p.entry-1)*d+.0011;
   const stop=step(p.entry*(1+d*Math.max(.0025,extra)),r.tick,d>0);`);
 const [baseEngine,protectEngine]=await Promise.all([controls,adjusted].map(adapt));
 for(const capital of [100,50])for(const id of modes)for(const delay of cost===1?[0,1]:[0]){
  const d=createPaper(capital);d.cfg=id;d.barUsed={};Object.assign(d,{switchAt:lo,start:lo,last:lo-1,end:hi});
  d.latest=map(s=>{const [t,rate]=x[s].f.findLast(z=>z[0]<lo);return {t,rate}});
  variants.push({id,cost,delay,d,g:id==="FX"?baseEngine:protectEngine,ex:[0,0,0]});
 }
}
let signal,ctx;
for(let t=lo;t<hi;t+=M){
 const px=map(s=>x[s].m.get(t)[1]);assert(Object.values(px).every(a=>a>0));
 if(t%SPAN===0){
  if(t%H===0)ctx=map(s=>context(s,t));
  const by=map(s=>{
   const b=x[s],h=Math.floor(t/H)*H;
   const vols=Array.from({length:21},(_,n)=>{const a=t-(21-n)*SPAN;return [a,[0,1,2].reduce((sum,i)=>sum+b.v.get(a+i*FIVE)[5],0)]});
   const rows=bars(b,t,SPAN,32),e=ctx[s],hrs=e.hrs;
   const p=derive(rows,hrs,vols),dir=p.side,no={...p,side:0};
   const v=e.amp>=.03?p:no;
   const trend=e.regime==='up'?1:e.regime==='down'?-1:0;
   const a=trend===dir?v:no;
   const [rt,rate]=b.f.findLast(r=>r[0]<=t-H);
   assert(rt<=t-H&&t-rt<=9*H);
   const R=e.regime==='range'?extras(p,rows,hrs).R:a;
   if(v.side||R.side)meta.set(s+'-'+t,{regime:e.regime,adx:e.strength,amp:e.amp,dir4h:e.dir,btc:ctx.BTCUSDT.dir,oi:e.oi,flow:e.flow,good:e.good,rate,rel:e.change-ctx.BTCUSDT.change});
   const filtered=rate*dir>=.0001?no:v;
   return {G:v,FX:filtered,FXG:filtered,V:v,A:a,B:ctx.BTCUSDT.dir===-dir?no:v,R,O:e.oi>0?v:no,Q:dir*e.flow>0?v:no,QC:dir*e.flow>0&&e.good?v:no,
    F:rate*dir>=.0001?no:v,S:s==='BTCUSDT'||dir*(e.change-ctx.BTCUSDT.change)>0?v:no,C:v,X:v};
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
   if(why==='止盈')assert(net>=4);
   const key=s+'-'+(Math.floor(o.start/SPAN)*SPAN);
   assert(meta.has(key));trades.push({...meta.get(key),s,side:q>0?'long':'short',start:o.start,end:t,net,why,fee:o.fee+fee,fund,entry:o.entry,exit:px});
  }
  assert(!Object.keys(pending).length&&trades.length===a.closed&&a.ledger.filter(r=>r[7]===null).length===a.closed);
  assert(a.wins===trades.filter(r=>r.net>0).length);
  assert(Math.abs(a.eq-d.capital-trades.reduce((m,z)=>m+z.net,0))<1e-7);
  results.push({id,cost,delay,k,eq:a.eq,closed:a.closed,w:a.wins,dd:a.dd,capital:d.capital,peak:ex[2],mixed:ex[1],ex:ex[0]/((hi-lo)/M),trades});
 }
}
fs.writeFileSync(new URL('./follow-'+stage+'.json',import.meta.url),JSON.stringify({lo,hi,results}));
console.log('OK',results.length,'scenarios with reconciled ledger, correct direction, size, wins and verified profit floor');
