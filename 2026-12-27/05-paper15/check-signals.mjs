// Offline parity check against the published 05-pullback/reference. Run from this directory.
import {pricePlan,resolveSignal} from './market.mjs';
import {pathToFileURL,fileURLToPath} from 'node:url';
import path from 'node:path';
import fs from 'node:fs';
import assert from 'node:assert/strict';
const base=path.resolve(process.argv[2]||fileURLToPath(new URL('../../2026-12-25/05-pullback/',import.meta.url)));
const {sig}=await import(pathToFileURL(path.join(base,'rules.mjs')));
const {x,pairs,bars,H,Q,FIVE,begin,until,cn}=await import(pathToFileURL(path.join(base,'frozen/inputs.mjs')));
const waiting={};let checks=0,signals=0,ret=0,calls=0;
for(let t=begin;t<until;t+=Q){
 const details={};
 for(const s of pairs){
  const b=x[s],r=bars(b,t,Q,32),h=Array.from({length:100},(_,j)=>b.hour.get(Math.floor(t/H)*H-(100-j)*H));
  const v=Array.from({length:21},(_,j)=>{const u=t-(21-j)*Q;return [u,[0,1,2].reduce((n,k)=>n+b.v.get(u+k*FIVE)[5],0)]});
  details[s]={plan:pricePlan(r,h),h,v};
 }
 for(const s of pairs){
  const {plan,h,v}=details[s],peer=pairs.find(x=>x!==s);
  const f=resolveSignal(s,plan,h,plan.needed?v:null,details[peer].plan.trend,waiting),r=sig.get(t)[s];
  assert.equal(f.code.B,r.code.B,s+' '+cn(t));
  assert.equal(f.edges.B,r.edges.B);assert.equal(f.start.B,r.start.B);assert.equal(f.type.B,r.type.B);
  assert(Math.abs(f.er-r.er)<1e-9);
  if(plan.needed)calls++;
  if(f.code.B)signals++;
  if(f.type.B==='retest')ret++;
  checks++;
 }
}
console.log('PASS signal parity',checks,signals,ret,calls);
