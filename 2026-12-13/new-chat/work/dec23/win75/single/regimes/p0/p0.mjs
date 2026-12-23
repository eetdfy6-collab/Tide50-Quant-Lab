// Node.js offline. Run locally, pass the absolute path to study as argv[2].
import assert from 'node:assert/strict';
import fs from 'node:fs';import {pathToFileURL} from 'node:url';
import {fileURLToPath} from "node:url";
const root=fileURLToPath(new URL("../../",import.meta.url)),study=process.argv[2],file=(d,n)=>pathToFileURL(d+'/'+n);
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

const here=fileURLToPath(new URL(".",import.meta.url));
const local=f=>JSON.parse(fs.readFileSync(here+f,'utf8'));
const stage=process.argv[3]||'history',cut=end+5*DAY,tailEnd=cut+130*H;
const lo=stage==='hold'?end-73*DAY:stage==='recent'?cut:end-54*DAY,hi=stage==='hold'?end-60*DAY:stage==='recent'?tailEnd:cut;
const results=[],rates=new Map(),variants=[],meta=new Map();
function aggregate(m,t,n,span){
 const set=Array.from({length:n},(_,i)=>m.get(t+i*span));
 assert(set.every((r,i)=>r&&r[0]===t+i*span));
 return [t,set[0][1],Math.max(...set.map(q=>q[2])),Math.min(...set.map(q=>q[3])),set.at(-1)[4]];
}
for(const s of pairs){
 const b=x[s],sym=s.slice(0,-4);
 const get=k=>local('../data/'+sym+'-'+k+'.json');
 for(const [k,old] of [['oi','oih'],['flow','flowh']]){
  for(const r of get(k))if(r[0]>=end)b[old].set(r[0],r);
 }
 const ratesEx=get('f');b.f=b.f.filter(r=>r[0]<cut).concat(ratesEx.filter(r=>r[0]>=cut));
 assert(b.f.every(([t,r],j)=>Number.isFinite(r)&&(!j||t>b.f[j-1][0]&&t-b.f[j-1][0]<=8*H)));
 for(const k of ['m','v'])for(const r of get(k))b[k].set(r[0],r);
 for(let t=cut;t<tailEnd;t+=FIVE)b.five.set(t,aggregate(b.m,t,5,M));
 for(let t=cut;t<tailEnd;t+=H)b.hour.set(t,aggregate(b.m,t,60,M));
 if(stage==='hold'){
  for(const k of ['warm','m','v'])for(const r of local('data/'+sym+'-'+k+'.json'))b[k==='warm'?'hour':k].set(r[0],r);
  for(let t=lo-8*H;t<lo+7*DAY;t+=FIVE)b.five.set(t,aggregate(b.m,t,5,M));
  for(let t=lo;t<lo+7*DAY;t+=H)b.hour.set(t,aggregate(b.m,t,60,M));
 }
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
 if(stage!=='hold')assert(flow&&oi&&old&&old[1]>0&&flow[1]+flow[2]>0,'missing side data '+s+' '+new Date(ts).toISOString());
 const vol=Array.from({length:12},(_,i)=>b.v.get(ts+i*FIVE)[5]).reduce((m,n)=>m+n,0);
 return {hrs,amp,dir,strength,regime,change:last/hrs.at(-25)[4]-1,flow:flow?(flow[2]-flow[1])/(flow[1]+flow[2]):null,oi:oi&&old?oi[1]/old[1]-1:null,good:!!flow&&Math.abs((flow[1]+flow[2])/vol-1)<=.01};
}
// Estimates use the confirmed close. Do not use subsequent prices or future funding here.
function room(s,t,i){
 const b=x[s],px=i.close,side=i.side,sl=.0006,fee=.0005,r=rules[s];
 const fill=px*(1+side*sl),q=side*150/fill;
 const stop=Math.max(.008,Math.min(.02,2*i.atr/px));
 const take=(side>0?Math.floor:Math.ceil)(fill*(1+side*2*stop)/r.tick)*r.tick;
 const paid=(q*fill+4+150*fee)/((q-Math.abs(q)*fee)*(1-side*sl));
 const need=Math.max(side*(paid/px-1),side*(take/px-1));
 const midnight=Math.floor((t+8*H)/DAY)*DAY-8*H;
 const prior=Array.from({length:24},(_,j)=>b.hour.get(midnight-(24-j)*H));
 const barrier=side>0?Math.max(...prior.map(z=>z[2])):Math.min(...prior.map(z=>z[3]));
 const space=side*(barrier/px-1);
 const hrs=ctx[s].hrs.slice(-96);
 let hits=0;
 for(let j=0;j<96;j+=12){
  const seg=hrs.slice(j,j+12);
  const best=side>0?Math.max(...seg.map(z=>z[2])):Math.min(...seg.map(z=>z[3]));
  if(side*(best/seg[0][1]-1)>=need)hits++;
 }
 return {need,space,hits,distance:side*(px-i.edge)/i.atr};
}
const wait={T:{},H:{}};
function retest(id,s,t,p,f,e,rate){
 const old=wait[id][s],last=x[s].five.get(t-FIVE);
 const reject={...p,side:0};
 if(!old){
  if(!f.side||f.entryType!=='breakout')return f;
  wait[id][s]=f;
  return reject;
 }
 const side=old.side;
 const mark=(status)=>{events.push({id,s,start:old.bar,t,side,status});delete wait[id][s]};
 if(side!==p.trend||e.amp<.03||side*rate>=.0001||side*(p.close-old.edge)<=0){mark('失效');return reject}
 const rows=bars(x[s],t,SPAN,32),z=rows.at(-1);
 const touch=id==='T'?old.edge+side*.25*old.atr:(old.edge+old.close)/2;
 const touched=side*((side>0?z[3]:z[2])-touch)<=0;
 if(touched&&side*(z[4]-z[1])>0){
  mark('已确认');
  return {...p,side,entryType:'retest',setup:'回测确认',edge:old.edge,origin:old.bar,volumeRatio:old.volumeRatio};
 }
 if(t-old.bar>=4*SPAN)mark('超时');
 return reject;
}
const modes=['FXG','D','T','H','P','W','K'],events=[];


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
  const d=createPaper(capital);d.cfg='FXG';d.barUsed={};Object.assign(d,{switchAt:lo,start:lo,last:lo-1,end:hi});
  d.latest=map(s=>{const [t,rate]=x[s].f.findLast(z=>z[0]<lo);return {t,rate}});
  variants.push({id,cost,delay,d,g:protectEngine,ex:[0,0,0]});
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
   const [rt,rate]=b.f.findLast(r=>r[0]<=t-H);
   assert(rt<=t-H&&t-rt<=9*H);
   const f=dir&&e.amp>=.03&&dir*rate<.0001&&t>lo?p:no;
   const T=retest('T',s,t,p,f,e,rate),L=retest('H',s,t,p,f,e,rate);
   const data={regime:e.regime,adx:e.strength,amp:e.amp,dir4h:e.dir,btc:ctx.BTCUSDT.dir,rate};
   const base=s+'-'+t;
   for(const [mode,item] of [['T',T],['H',L]])if(item.side){
    meta.set(mode+base,{...data,...room(s,t,item),kind:item.entryType,origin:item.origin||t,vr:item.volumeRatio});
   }
   if(!f.side)return {FXG:no,D:no,T,H:L,P:no,W:no,K:no};
   const feat=room(s,t,f),last=rows.at(-1);
   const candle=(last[4]-last[3])/(last[2]-last[3]||1);
   meta.set(base,{...data,...feat,kind:f.entryType,origin:t,vr:f.volumeRatio,quality:dir>0?candle:1-candle});
   const D=feat.distance<=1,P=feat.space<=0||feat.space>=feat.need,W=feat.hits>=2;
   return {FXG:f,D:D?f:no,T,H:L,P:P?f:no,W:W?f:no,K:D&&P&&W?f:no};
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
   const key=(id==='T'||id==='H'?id:'')+s+'-'+(Math.floor(o.start/SPAN)*SPAN);
   assert(meta.has(key));trades.push({...meta.get(key),s,side:q>0?'long':'short',start:o.start,end:t,net,why,fee:o.fee+fee,fund,entry:o.entry,exit:px});
  }
  assert(!Object.keys(pending).length&&trades.length===a.closed&&a.ledger.filter(r=>r[7]===null).length===a.closed);
  assert(a.wins===trades.filter(r=>r.net>0).length);
  assert(Math.abs(a.eq-d.capital-trades.reduce((m,z)=>m+z.net,0))<1e-7);
  results.push({id,cost,delay,k,eq:a.eq,closed:a.closed,w:a.wins,dd:a.dd,capital:d.capital,peak:ex[2],mixed:ex[1],ex:ex[0]/((hi-lo)/M),trades});
 }
}
fs.writeFileSync(new URL('./'+stage+'.json',import.meta.url),JSON.stringify({lo,hi,results,events}));
console.log('OK',results.length,'scenarios with reconciled ledger, correct direction, size, wins and verified profit floor');
