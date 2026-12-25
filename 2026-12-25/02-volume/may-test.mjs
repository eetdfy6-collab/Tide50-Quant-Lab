import fs from 'node:fs';
import {derive,SPAN,VARIANTS} from './adaptive.mjs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
const from=Date.parse('2026-05-01T00:00:00+08:00'),to=Date.parse('2026-06-01T00:00:00+08:00');
const cn=t=>new Date(t+28800000).toISOString().slice(0,16).replace('T',' ');
const events=[];
for(const [s,sha] of [['BTC','cc9125040f5aa029d5362b41ef7ec255822860e860681409289fef475197a95f'],['ETH','69046cff48e9d9ab6031e48bb583efbff1bde90e98a8fa5e9fb73b6b9f4d7798']]){
 const src=fs.readFileSync(new URL('may/'+s+'.json',import.meta.url));assert.equal(createHash('sha256').update(src).digest('hex'),sha);
 const {q,v,h}=JSON.parse(src);
 for(const [rows,step,n] of [[q,SPAN,32],[v,SPAN,32],[h,3600000,100]]){
  assert.equal(rows.length,n+(to-from)/step);
  assert(rows.every((r,j)=>r[0]===from+(j-n)*step&&r.every(Number.isFinite)));
 }
 for(let t=from;t<to;t+=SPAN){
  const j=(t-from)/SPAN,u=Math.floor((t-from)/3600000);
  const rows=q.slice(j,j+32),hours=h.slice(u,u+100),vol=v.slice(j+11,j+32);
  const fixed=derive(rows,hours,vol,'fixed');
  for(const k of VARIANTS){
   const pre=derive(rows,hours,null,k);const a=derive(rows,hours,vol,k);
   if(!a.side)continue;
   assert(pre.needsVolume&&pre.side===0);
   const ent=j+32,exit=ent+16;
   if(exit>=q.length)continue;
   assert.equal(q[ent][0],t);assert.equal(q[exit][0]-q[ent][0],14400000);
   const gross=(q[exit][4]/q[ent][4]-1)*a.side*10000;
   events.push({version:k,symbol:s,signal:cn(t),side:a.side,isNew:+!fixed.side,entry_time:cn(t+SPAN),price:q[ent][4],end_time:cn(t+17*SPAN),out:q[exit][4],gross,net22:gross-22,net44:gross-44});
  }
 }
}
for(const k of VARIANTS)for(const kind of [0,1]){
 const a=events.filter(r=>r.version===k&&r.isNew===kind);
 if(!a.length)continue;
 console.log(k,kind?'new':'base',a.length,a.filter(x=>x.net22>0).length,(a.reduce((n,r)=>n+r.net22,0)/a.length).toFixed(3),(a.reduce((n,r)=>n+r.net44,0)/a.length).toFixed(3));
}
const table='\ufeff'+[Object.keys(events[0]),...events.map(v=>Object.values(v))].map(r=>r.join(',')).join('\r\n')+'\r\n';
const out=new URL('may-check.csv',import.meta.url);
if(process.argv.includes('--save')&&!fs.existsSync(out))fs.writeFileSync(out,table,{flag:'wx'});
assert(fs.readFileSync(out,'utf8')===table);console.log('PASS May',events.length);
