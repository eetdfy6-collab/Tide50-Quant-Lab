import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {pathToFileURL} from 'node:url';
import {base,verified,hashes} from './data.mjs';
function patch(s,sub,rep){
 assert.equal(s.split(sub).length,2,sub);return s.replace(sub,rep);
}
function src(n){return verified(path.join(base,n),n).replaceAll("'./data.mjs'","'"+pathToFileURL(path.join(base,'data.mjs')).href+"'").replaceAll("'./signals.mjs'","'"+pathToFileURL(path.join(base,'signals.mjs')).href+"'")}
const asUrl=s=>'data:text/javascript;base64,'+Buffer.from(s).toString('base64');
verified(path.join(base,'wait-plan.md'),'wait-plan.md');
verified(path.join(base,'wait.mjs'),'wait.mjs');
let e=src('sim.mjs');
e=patch(e,"const base=id==='A0',","const variant=id; id='A0';const base=true,");
e=patch(e,'const pos=new Map(),','const queue=new Map(),pos=new Map(),');
e=patch(e,'  if(!pos.size&&!want.length)',"  if(!pos.size&&!want.length&&!queue.size)");

e=patch(e,'  if(!pos.size&&!allow)',"  if(!pos.size&&!allow&&!queue.size)");
e=patch(e,"  if(allow)for(const s of want){",`
  const offers=new Map();
  for(const [s,u] of queue){
   if(t-u.bar>=H){queue.delete(s);continue}
   const last=x[s].m.get(t-M),d=u.code[id],level=u.close*(1-d*.008);
   if(t>u.bar+delay*M && (d>0?last[3]<=level:last[2]>=level)){
    queue.delete(s);
    if(!pos.has(s)&&ind[s].trend*d>=0)offers.set(s,{...u,close:level,type:{A0:'wait'}});
   }
  }
  if(allow)for(const s of want){
   const i=ind[s],d=i.code[id];
   if(queue.has(s)||offers.has(s)||used[s]===i.bar||pos.has(s))continue;
   const waiting=variant==='C3'||(d<0&&(variant==='C2'||(variant==='C1'&&s==='BTCUSDT')));
   if(waiting){queue.set(s,i);used[s]=i.bar}
   else offers.set(s,i);
  }
  for(const s of pairs){
   if(!offers.has(s))continue;
`);
e=patch(e,'   if(used[s]===bar||pos.has(s))continue;', '   if(pos.has(s))continue;');
e=patch(e,'   const i=ind[s],d=i.code[id],r=lots[s]', '   const i=offers.get(s),d=i.code[id],r=lots[s]');
e=patch(e,'2*i.atr/i.close','2*i.atr/sig.get(i.bar)[s].close');
e=patch(e,'signal:bar,kind:i.type[id]','signal:i.bar,kind:i.type[id]');
e=patch(e,'used[s]=bar;','used[s]=i.bar;');
e=patch(e,'const stat={id,mode','const stat={id:variant,mode');
let root=src('run.mjs');
root=patch(root,"'./sim.mjs'","'"+asUrl(e)+"'");
root=patch(root,'import {ids,counts,reasons}',"const ids=['C0','C1','C2','C3'];import {counts,reasons}");
root=patch(root,"const label=blind?'june':'history';","const label=blind?'waitjune':'waithistory';");
await import(asUrl(root));
