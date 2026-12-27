// Ex post diagnostic, never imported by the account engines.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {M,Q,H,x,cn} from './lab/src/inputs.mjs';
const stamp=s=>Date.parse(s.replace(' ','T')+':00+08:00');
const orders=JSON.parse(fs.readFileSync('runs/main.json')).trades.filter(r=>['dev','check'].includes(r.g)&&r.n==='A'&&r.type==='fast');
const result=[];
for(const r of orders){
 const t=stamp(r.entry),end=stamp(r.end),exit=stamp(r.exit),target=t+12*H,m=x[r.s].m;
 const move=px=>r.d*(px/r.entryPrice-1)/r.risk;
 const val=u=>move(u===end?m.get(u-M)[4]:m.get(u)[1]);
 let first=null,half=null,back=null,worst=0,trail=null;
 for(let u=t+M;u<=exit;u+=M){
  const z=val(u);worst=Math.min(worst,z);
  if(!half&&z>=.5)half=cn(u);
  if(!first&&z>=1)first=cn(u);
  if(u<exit&&!trail&&((r.d>0&&z>=1)||(r.d<0&&u%Q===0&&move(m.get(u-M)[4])>=1)))trail=cn(u);
  if(!back&&u%Q===0&&r.d*(m.get(u-M)[4]-r.edge)<=0)back=cn(u);
 }
 assert.equal(first,r.first);
 const record={g:r.g,k:r.k,entry:r.entry,exit:r.exit,s:r.s,d:r.d,why:r.why,net:r.net,peakR:r.peakR,worst,half,first,trail,back,recheck:null,late1:null,late2:null,adverse2:null,sequence:null};
 if(!first&&r.why==='止损'){
  if(target>=end)record.sequence='观察不足';
  else{
   record.recheck=cn(target);
   for(let u=exit;u<=target;u+=M){
    const z=val(u);
    if(!record.late1&&z>=1)record.late1=cn(u);
    if(!record.late2&&z>=2)record.late2=cn(u);
    if(!record.adverse2&&z<=-2)record.adverse2=cn(u);
   }
   const {late1,adverse2}=record;
   record.sequence=late1&&(!adverse2||late1<adverse2)?'先到正1R':adverse2?'先到负2R':'均未到';
  }
 }
 result.push(record);
}
const b=JSON.stringify(result),file='runs/path.json';
if(!fs.existsSync(file)&&process.argv.includes('--save'))fs.writeFileSync(file,b,{flag:'wx'});
assert.equal(fs.readFileSync(file,'utf8'),b);
console.log('PASS path',result.length,'fast',result.filter(i=>i.sequence).length,'stopped before 1R');
