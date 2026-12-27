// Reprice an early exit on exactly the same original trade, with no new entry.
import {M,H,Q,cn,x,funds} from './lab/src/inputs.mjs';
import fs from 'node:fs';
import assert from 'node:assert/strict';
const dt=t=>Date.parse(t.replace(' ','T')+':00+08:00');
const z=JSON.parse(fs.readFileSync('runs/main.json')),a=z.trades.filter(r=>['dev','check'].includes(r.g)&&r.n==='A'&&r.type==='fast');
const out=[];
for(const r of a){
 const {s,d,edge,entryPrice,net,q}=r,b=x[s],entry=dt(r.entry),exit=dt(r.exit),t=dt(r.signal);
 let lost=0;
 for(let k=1;k<=4;k++)if(d*(b.m.get(t+Q*k-M)[4]-edge)<=0){lost=k;break}
 assert.equal(lost,r.lost);
 const action=lost?t+lost*Q+M:null;
 const live=action!==null&&action<exit;
 const close=live?action:exit;
 let funding=0,best=0,worst=0,one=null,two=null;
 const risk=Math.min(.02,Math.max(.008,2*r.A/r.C));
 for(let u=entry+M;u<=exit;u+=M){
  for(const f of funds.get(u)||[])if(u<=close&&f.s===s)funding-=q*f.rate*f.price;
  const mark=u===dt(r.end)?b.m.get(u-M)[4]:b.m.get(u)[1];
  const move=d*(mark/entryPrice-1);
  best=Math.max(best,move);worst=Math.min(worst,move);
  if(move>=risk&&!one)one=cn(u);
  if(d*(mark-r.take)>=0&&!two)two=cn(u);
 }
 const fill=live?b.tick.get(close)[1]*(1-d*.0006):r.exitPrice;
 const lossNet=q*(fill-entryPrice)-Math.abs(q)*.0005*(fill+entryPrice)+funding;
 if(!live)assert(Math.abs(net-lossNet)<1e-7);
 out.push({k:r.k,live,action:action?cn(action):null,earlyExit:cn(close),lossNet,delta:lossNet-net,one,two,bestR:best/risk,worstR:worst/risk});
}
const str=JSON.stringify(out),p='runs/early.json';
if(!fs.existsSync(p)&&process.argv.includes('--save'))fs.writeFileSync(p,str,{flag:'wx'});
assert.equal(str,fs.readFileSync(p,'utf8'));
console.log('PASS',out.length,'fixed entries,',out.filter(v=>v.live).length,'earlier exits');
