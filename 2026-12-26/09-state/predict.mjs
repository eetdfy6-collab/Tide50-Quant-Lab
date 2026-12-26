import assert from 'node:assert/strict';
import {sig} from './lab/regime.mjs';
import {signals} from './lab/wave.mjs';
import {x,pairs,M,H,Q,FIVE,begin,until,cn,to} from './lab/src/inputs.mjs';
import {simulate} from './lab/src/engine.mjs';
import {table,save} from './lab/case.mjs';
import fs from 'node:fs';
export const hold=process.argv.includes('--hold'),prefix=hold?'hold':'history';
const jan=Date.parse('2026-01-01T00:00:00+08:00');
export const identify=c=>c.s+'/'+c.bar;
export function features(c){
 const t=c.bar,s=c.s,b=x[s],u=pairs.find(i=>i!==s),p=x[u],d=c.code.L;
 const z=b.five.get(t-FIVE),h=sig.get(Math.floor(t/Q)*Q);
 const a=c.atr,px=z[4],o=p.five.get(t-FIVE),peerATR=h[u].atr;
 const start=t-73*FIVE;
 const low=c.box.mid-(c.box.high-c.box.low)/1.4,high=2*c.box.mid-low,w=high-low;
 let edgeN=0,cross=0,prev=0;
 for(let j=start;j<t-FIVE;j+=FIVE){
  const bar=b.five.get(j);assert(bar[0]+FIVE<=t-FIVE);
  const side=Math.sign(bar[4]-c.box.mid);
  if(side&&prev&&prev!==side)cross++;
  if(side)prev=side;
  if(j>=t-13*FIVE&&d*(bar[4]-c.box.limit)<=0)edgeN++;
 }
 const width=100*w/c.box.mid,room=100*d*((d>0?c.box.high:c.box.low)/px-1);
 const recoil=d*(px-z[d>0?3:2]),recovery=recoil/(z[2]-z[3]);
 const sweep=d*(px-c.edges.L)/a,spike=recoil/a;
 const shift=d*(b.five.get(t-2*FIVE)[4]-b.five.get(start)[1])/w;
 const pressure=-d*(b.five.get(t-2*FIVE)[4]-b.five.get(t-13*FIVE)[1])/a;
 const peer5=d*(o[4]-o[1])/peerATR,peer15=d*(o[4]-p.five.get(t-3*FIVE)[1])/peerATR;
 assert(z[0]+FIVE===t&&o[0]+FIVE===t&&z[4]===c.close&&d*(z[4]-z[1])>0);
 const rule={A:+(width>=4&&room>=2),B:+(c.ratio>=2&&recovery>=2/3),C:+(Math.abs(shift)<=1/3&&cross>=2),D:+(pressure>=2&&spike>=.5&&peer5>0),E:+(edgeN<2&&peer15>=-1)};
 const fields={width,room,er:c.er,peerER:h[u].er,edgeN,cross,shift,absShift:Math.abs(shift),logVol:Math.log(c.ratio),recovery,spike,sweep,pressure,peer5,peer15,atr:100*a/px,side:d,eth:+(s==='ETHUSDT')};
 assert(Object.values(fields).every(Number.isFinite));
 return {fields,rule};
}
function solve(A){
 for(let j=0;j<A.length;j++){
  let k=j;
  for(let i=j+1;i<A.length;i++)if(Math.abs(A[i][j])>Math.abs(A[k][j]))k=i;
  [A[j],A[k]]=[A[k],A[j]];
  const v=A[j][j];assert(Math.abs(v)>1e-9);
  A[j]=A[j].map(x=>x/v);
  for(let i=0;i<A.length;i++)if(i!==j){const a=A[i][j];A[i]=A[i].map((x,k)=>x-a*A[j][k]);}
 }
 return A.map(z=>z.at(-1));
}
const sum=a=>a.reduce((s,v)=>s+v,0),clamp=z=>Math.max(-3,Math.min(3,z));
const vec=(r,m)=>[1,...m.fields.map((k,i)=>clamp((r[k]-m.mean[i])/m.sd[i]))];
const predict=(r,m)=>sum(vec(r,m).map((z,i)=>z*m.beta[i]));
function train(records,fields){
 const a=records.filter(z=>z.t<jan&&z.exit<jan&&z.bp!==null&&z.why!=='END');
 assert(a.length>150&&a.every(z=>z.exit>=z.t+M));
 const bins=new Map(),key=z=>z.s+'/'+Math.floor(z.t/H);
 for(const z of a)bins.set(key(z),(bins.get(key(z))||0)+1);
 const weights=a.map(z=>1/bins.get(key(z))/bins.size);
 const avg=fn=>sum(a.map((z,i)=>fn(z)*weights[i]));
 const mean=fields.map(k=>avg(z=>z[k])),sd=fields.map((k,i)=>Math.sqrt(avg(z=>(z[k]-mean[i])**2))||1);
 const fit={fields,mean,sd,n:a.length,hours:bins.size,lastExit:cn(Math.max(...a.map(z=>z.exit)))};
 const p=fields.length+1,A=Array.from({length:p},(_,i)=>Array.from({length:p+1},(_,j)=>+(i===j&&!!i)*.10));
 a.forEach((r,j)=>{const v=vec(r,fit),y=[...v,r.bp];for(let k=0;k<p;k++)for(let l=0;l<=p;l++)A[k][l]+=weights[j]*v[k]*y[l]});
 fit.beta=solve(A);
 const scores=a.map(r=>predict(r,fit)).sort((a,b)=>a-b);
 fit.cuts=[1,2,3,4].map(i=>scores[Math.floor(i*scores.length/5)]);
 return fit;
}
const bucket=[],events=[];
for(const [bar,list] of signals)for(const c of list){
 if(c.ratio<1)continue;
 const {fields,rule}=features(c);
 const r=simulate('L',bar,Math.min(until,bar+13*H),100,5,6,1,{model:'C',turn:true,maker:2,rule:'tick',E:true,B:true,wave:true,solo:true,volume:true,only:c});
 assert(!r.stat.breach&&r.trades.length<=1);
 const p=r.trades[0];if(p)assert(p.signal===c.bar&&p.s===c.s&&p.in>=c.bar+M);
 bucket.push({t:c.bar,s:c.s,date:cn(c.bar),ratio:c.ratio,...fields,...rule,enter:p?.in,exit:p?.out,why:p?.why,bp:p?1e4*p.net/p.notional:null,net:p?.net});
 events.push([bar,c]);
}
const model=hold?JSON.parse(fs.readFileSync('out/model.json','utf8')):train(bucket,Object.keys(features(events[0][1]).fields));
save('model.json',JSON.stringify(model,null,2)+'\n');
export const active=['V','A','B','C','D','E','R'],selected=Object.fromEntries(active.map(k=>[k,new Map()]));
export const lookup=new Map();
for(const [j,z] of bucket.entries()){
 const [bar,c]=events[j];
 z.score=predict(z,model);z.R=+(z.score>0);z.rank=1+model.cuts.filter(v=>z.score>v).length;
 for(const k of active)if(k==='V'||z[k]){
  const q=selected[k];if(!q.has(bar))q.set(bar,[]);q.get(bar).push(c)
 }
 lookup.set(identify(c),z)
}
table(prefix+'-signals',bucket);
console.log('PASS signals',prefix,bucket.length,'eligible',bucket.filter(z=>z.enter).length,'training',model.n,'hours',model.hours,'last',model.lastExit,'cuts',model.cuts);
