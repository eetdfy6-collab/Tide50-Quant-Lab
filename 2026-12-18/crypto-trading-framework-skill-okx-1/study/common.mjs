import fs from 'node:fs';import assert from 'node:assert/strict';import {derive} from './src/rules.mjs';import {pairs,FIVE,H,M,DAY,sizing} from './src/engine.mjs';
export {pairs,FIVE,H,M,DAY,assert,fs};
export const end=Date.parse('2026-12-13T00:00+08:00'),start=end-66*DAY,E=1797525600000;
export const read=f=>JSON.parse(fs.readFileSync(f,'utf8')),write=(f,x)=>fs.writeFileSync(f,JSON.stringify(x)),map=f=>Object.fromEntries(pairs.map(s=>[s,f(s)]));
const files=fs.readdirSync('data');
function load(s,k,lo=0){
 const combo='bulk/'+s+'-'+k+'.json';
 if(fs.existsSync(combo))return new Map(read(combo).filter(r=>r[0]>=lo).map(r=>[r[0],r]));
 const prefix=s.slice(0,-4)+'-'+k+'-';
 let out=new Map();
 for(const f of files.filter(x=>x.startsWith(prefix)&&x.endsWith('.json')&&+x.slice(prefix.length,-5)>lo)){
  const rows=read('data/'+f);
  for(const r of rows){
   if(+r[0]<lo)continue;
   if(!['oi','flow','oih','flowh'].includes(k)){assert.equal(r.at(-1),'1');assert(+r[3]>0&&+r[2]>=Math.max(+r[1],+r[4])&&+r[3]<=Math.min(+r[1],+r[4]));}
   out.set(+r[0],r.map(Number));
  }
 }
 return out
}
export const raw=(s,k)=>read('data/'+s.slice(0,-4)+'-'+k+'-0.json');
export const rules=map(s=>{const r=raw(s,'r')[0],unit=r.ctVal*r.ctMult;assert.equal(r.instId,s.slice(0,-4)+'-USDT-SWAP');assert(r.lever>=30&&r.state==='live'&&r.ctType==='linear');return {tick:+r.tickSz,minqty:r.minSz*unit,maxqty:r.maxMktSz*unit,step:r.lotSz*unit,minimum:0,unit,lever:r.lever}});
function group(rs){return [rs[0][0],rs[0][1],Math.max(...rs.map(x=>x[2])),Math.min(...rs.map(x=>x[3])),rs.at(-1)[4]]}
function from(m,t,n,span){return Array.from({length:n},(_,j)=>{const b=m.get(t-(n-j)*span);assert(b,'gap '+new Date(t-(n-j)*span).toISOString());return b})}
export function market(s,live){
 const lo=live?end-DAY:start,hi=live?E:end;
 const m=load(s,'m',lo),v=load(s,'v',lo),five=new Map(),hour=new Map(),f=raw(s,'f').map(x=>[+x.fundingTime,+x.realizedRate]).sort((a,b)=>a[0]-b[0]);
 assert(f[0][0]<lo&&f.every(([t,r],i)=>Number.isFinite(r)&&(!i||t>f[i-1][0])));
 let mismatch=0,hm=0;const direct=load(s,'s'),hr=load(s,'h');
 for(let t=lo;t<hi;t+=FIVE){
  const b=group(from(m,t+FIVE,5,M));five.set(t,b);
  if(direct.has(t)&&b.some((x,i)=>x!==direct.get(t)[i]))mismatch++;
  assert(v.has(t),'missing vol '+s+' '+t);
  if((t+FIVE)%H===0){const h=group(from(five,t+FIVE,12,FIVE));hour.set(h[0],h);if(hr.has(h[0])&&h.some((x,i)=>x!==hr.get(h[0])[i]))hm++}
 }
 if(live){console.log(s,'5m/1h OHLC differences',mismatch,hm);for(const [t,b] of direct)five.set(t,b);for(const [t,b] of hr)hour.set(t,b)}
 return {s,m,v,f,five,hour,oih:load(s,'oih'),flowh:load(s,'flowh'),flow:live?load(s,'flow'):null,oi:live?load(s,'oi'):null,index:live?load(s,'i'):null}
}
const med=a=>{a.sort((x,y)=>x-y);return (a[9]+a[10])/2};
export function bars(x,t,span,n){return span===FIVE?from(x.five,t,n,FIVE):Array.from({length:n},(_,j)=>group(from(x.five,t-(n-j-1)*span,3,FIVE)))}
export function signals(x,t){
 const five=from(x.five,t,100,FIVE),hour=from(x.hour,Math.floor(t/H)*H,100,H);
 const newer=derive(five,hour),older=derive(five,hour,{breakout:'reclaim',base:'confirm'});
 return {edge:newer.breakout,old:older.breakout,base:newer.base}
}
export function feat(x,i,dir=i.side){
 const {bar:t,span,atr,model}=i,isOld=model==='reclaim',isBase=model==='confirm',b=bars(x,t,span,22),last=b.at(-1),prior=b.slice(isBase?0:1,isBase?20:21);
 const hi=Math.max(...prior.map(q=>q[2])),lo=Math.min(...prior.map(q=>q[3]));
 const edge=(isOld?-dir:dir)>0?hi:lo,dist=(last[4]-edge)*dir/atr;
 const touch=dir*(last[dir>0?3:2]-edge)<=0&&dist>0;
 const vols=Array.from({length:21},(_,j)=>from(x.v,t-j*span,span/FIVE,FIVE).reduce((n,v)=>n+v[5],0));
 const vr=vols[0]/med(vols.slice(1)),fund=x.f.findLast(r=>r[0]<t-15*M)?.[1]??null;
 const hrs=from(x.hour,Math.floor(t/H)*H,24,H),h=Math.max(...hrs.map(r=>r[2])),l=Math.min(...hrs.map(r=>r[3])),level=(hrs.at(-1)[4]-(h+l)/2)/(h-l);
 const day=Math.floor((t-1)/DAY)*DAY,prev=from(x.hour,day,24,H),pdH=Math.max(...prev.map(r=>r[2])),pdL=Math.min(...prev.map(r=>r[3]));
 return {dir,edge,hi,lo,dist,touch,atr,vr,fund,level,trend:i.trend,atrp:100*atr/i.close,prevClose:b.at(-2)[4],close:i.close,low:last[3],high:last[2],pdH,pdL,ext:dir>0?i.close>pdH:i.close<pdL,regime:i.trend===0?'中部':i.trend===dir?'顺向':'逆向'};
}
export function after(x,t,dir,price,minutes){
 const rows=[];for(let j=0;j<minutes;j++){const r=x.m.get(t+j*M);if(!r)break;rows.push(r)}
 if(rows.length<minutes)return null;
 const hi=Math.max(...rows.map(r=>r[2])),lo=Math.min(...rows.map(r=>r[3])),ret=p=>100*dir*(p/price-1);
 return {fav:ret(dir>0?hi:lo),adv:ret(dir>0?lo:hi),end:ret(rows.at(-1)[4]),hi,lo}
}
