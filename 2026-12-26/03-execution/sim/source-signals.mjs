import assert from 'node:assert/strict';
import {derive} from '../frozen/base/archive/frozen/core/candidate.mjs';
import {x,bars,H,Q,FIVE,pairs,begin,until,cn,test} from './inputs.mjs';
const ema=rows=>{const a=[rows[0][4]];for(const p of rows.slice(1))a.push(a.at(-1)+2/21*(p[4]-a.at(-1)));return a;};
export const variants=process.argv.includes('--stage2')?[...'HIJ']:[...'ABCDEFG'];
export const sig=new Map(),counts=Object.fromEntries([...'ABCDEFGHIJ'].map(k=>[k,0]));
const waiting={};
export function early(r,h,ind){
 const d=ind.trend,atr=ind.atr,n=r.at(-1),prev=r.at(-2),range=n[2]-n[3],a=atr/n[4],m=ema(h);
 if(!d||ind.volumeRatio==null||ind.volumeRatio<3||a<.0025||a>.015||range<=0||range>3*atr)return null;
 if(d*(h.at(-1)[4]-m.at(-1))<=0||d*(m.at(-1)-m.at(-4))<=0||d*(n[4]-n[1])<=0)return null;
 const past=r.slice(-21,-1),edge=d>0?Math.max(...past.map(v=>v[2])):Math.min(...past.map(v=>v[3]));
 const shadow=d>0?n[2]-n[4]:n[4]-n[3];
 if(d*(prev[4]-edge)>0||d*(n[4]-edge)<.25*atr||shadow>.25*range)return null;
 return {side:d,edge};
}
for(let t=begin;t<until;t+=Q){
 const row={};
 for(const s of pairs){
  const b=x[s],r=bars(b,t,Q,32),h=Array.from({length:100},(_,j)=>b.hour.get(Math.floor(t/H)*H-(100-j)*H));
  const v=Array.from({length:21},(_,j)=>{const u=t-(21-j)*Q;return [u,[0,1,2].reduce((n,k)=>n+b.v.get(u+k*FIVE)[5],0)]});
  const i=derive(r,h,v),n=r.at(-1);
  assert(i.bar===t&&n[0]+Q===t&&h.at(-1)[0]+H<=t&&i.volumeRatio!=null&&v.at(-1)[0]+Q===t);
  const f={s,t,bar:t,close:i.close,atr:i.atr,trend:i.trend,v:i.volumeRatio,rate:b.f.findLast(([q])=>q<t)[1],code:{},start:{},type:{},edges:{}};
  function put(k,d,kind,edge,setup=t){
   assert(d===1||d===-1);assert(setup<=t&&edge>0&&!f.code[k]);
   f.code[k]=d;f.start[k]=setup;f.type[k]=kind;f.edges[k]=edge;counts[k]++;
  }
  if(i.side){
   for(const k of 'ABCDEF')put(k,i.side,i.entryType,i.edge);
  }else{
   const p=early(r,h,i);if(p)put('E',p.side,'fast',p.edge);
  }
  const ext=i.side&&i.entryType==='breakout'&&!(s==='BTCUSDT'&&i.side<0)&&i.side*(i.close-i.edge)>i.atr;
  const w=waiting[s];
  if(i.side&&!ext){put('G',i.side,i.entryType,i.edge);delete waiting[s]}
  else if(w){
   const d=w.d;
   if(t-w.t>H||d*(i.close-w.e)<=0||i.trend*d<0)delete waiting[s];
   else if(d*(n[d>0?3:2]-w.e)<=.25*w.a){put('G',d,'retest',w.e,w.t);delete waiting[s]}
   else if(t-w.t===H)delete waiting[s]
  }
  if(!f.code.G&&!waiting[s]&&ext)waiting[s]={d:i.side,t,e:i.edge,a:i.atr};
  row[s]=f;
 }
 for(const s of pairs){
  const f=row[s],peer=row[pairs.find(k=>k!==s)];
  if(f.code.E)for(const k of 'HIJ'){
   if(k==='J'&&f.type.E==='fast'&&peer.trend!==f.code.E)continue;
   f.code[k]=f.code.E;f.start[k]=t;f.type[k]=f.type.E;f.edges[k]=f.edges.E;counts[k]++;
  }
 }
 sig.set(t,row);
}
if(!process.argv.includes('--unseen')&&!process.argv.includes('--nov')&&!process.argv.includes("--new")&&!test&&!process.argv.includes('--reserve')&&!process.argv.includes('--may'))assert.equal(counts.A,346);
console.log('CANDIDATES',JSON.stringify(counts));
