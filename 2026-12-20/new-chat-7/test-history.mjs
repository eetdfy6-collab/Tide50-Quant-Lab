import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
const dir=process.argv[2],study=process.argv[3];
const {derive}=await import(pathToFileURL(dir+'/rules.mjs'));
const {derive:original}=await import('./rules.before.mjs');
process.chdir(study);
const {market,bars,H,FIVE,DAY,end,pairs}=await import(pathToFileURL(study+'/common.mjs'));
let n=0,request=0,valid=0;
for(const s of pairs){
 const x=market(s,false);
 for(let t=end-60*DAY;t<end;t+=3*FIVE){
  const hourEnd=Math.floor(t/H)*H,hr=Array.from({length:100},(_,j)=>x.hour.get(hourEnd-(100-j)*H));
  const rows=bars(x,t,3*FIVE,32);
  const volumes=Array.from({length:21},(_,j)=>{const b=t-(21-j)*3*FIVE;return [b,[0,1,2].reduce((n,i)=>n+x.v.get(b+i*FIVE)[5],0)]});
  const ref=original(rows,hr,volumes),pre=derive(rows,hr,null),next=pre.needsVolume?derive(rows,hr,volumes):pre;
  n++;if(pre.needsVolume)request++;if(next.side)valid++;
  for(const k of ['side','bar','reason','close','trend','atr','edge'])assert.equal(next[k],ref[k]);
  if(next.side)assert.deepEqual(next,ref);
 }
}
console.log({n,request,valid,reduction:1-request/n})
