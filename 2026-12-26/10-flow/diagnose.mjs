// Diagnostics only. No fitting. Matched opportunities, timing and cost sensitivity.
import {M,H,Q,cn,raw,times,seven,inspect,filter,features,key} from './flow.mjs';
import {simulate} from './lab/src/flow-engine.mjs';
import {table} from './lab/case.mjs';
import assert from 'node:assert/strict';
const p='1H',l=times.get(p).start,h=seven,day=24*H,cut=Math.floor((l+(seven-l)*2/3)/Q)*Q;
const featureMap=new Map(features.filter(z=>z.p===p&&!z.lag).map(z=>[key(z.s,z.t),z]));
const trades=[],stats=[],roll=[],isolated=[],days=[];
const picks=filter[p][0],strict=new Map(),minus=new Map();
for(const [bar,list] of picks.V){
 if(bar+Q<=l||bar>=h)continue;
 for(const c of list){
  if(c.bar<l||c.bar>=h)continue;
  const f=featureMap.get(key(c.s,c.bar));
  assert(f);const valid=f.ok&&f.J;
  if(valid&&f.volGap<.000001){
   if(!strict.has(bar))strict.set(bar,[]);strict.get(bar).push(c)
  }
  if(valid&&c.bar%H!==0){
   if(!minus.has(bar))minus.set(bar,[]);minus.get(bar).push(c)
  }
  const {trades:a}=simulate('L',bar,Math.min(h,bar+13*H),100,5,6,1,{model:'C',turn:true,maker:2,rule:'tick',E:true,B:true,wave:true,solo:true,volume:true,only:c});
  assert(a.length<=1);if(!a.length||a[0].why==='END')continue;
  const z=a[0];assert(z.signal===c.bar&&z.in>=c.bar+M);
  isolated.push({s:z.s,d:z.d,t:c.bar,time:cn(c.bar),entry:cn(z.in),exit:cn(z.out),why:z.why,net:z.net,bp:1e4*z.net/z.notional,ok:f.ok,F:f.F,A:f.A,G:f.G,O:f.O,I:f.I,J:f.J,S:f.S,SJ:f.SJ})
 }
}
function run(g,n,a,b,slip=6,which='normal'){
 const wave=n!=='EB',solo=!['EB','EJ','EV'].includes(n);
 const pick=which==='exact'?strict:which==='noHour'?minus:n==='EV'?picks.V:n==='EJ'?picks.J:picks[n];
 const {stat:r,trades:t}=simulate('L',a,b,100,5,slip,1,{model:'C',turn:true,maker:2,rule:'tick',E:true,B:true,wave,solo,volume:true,pick});
 assert(!r.breach&&r.minHead>0);
 return {g,n,slip,which,start:cn(a),end:cn(b),count:r.n,w:r.w,net:r.net,low:r.low,dd:r.dd,reb65:r.net+r.fees*.65,range:t.filter(z=>z.kind==='range').length,rangeNet:t.filter(z=>z.kind==='range').reduce((x,y)=>x+y.net,0)};
}
for(const [g,a,b] of [['early',l,cut],['test',cut,h],['pool',l,h],['nov',Date.parse('2026-11-01T00:00:00+08:00'),Date.parse('2026-12-01T00:00:00+08:00')]]){
 for(const n of ['EB','V','J','EJ','EV'])for(const slip of [1,3,6,10])stats.push(run(g,n,a,b,slip));
 for(const n of ['J','EJ'])for(const tag of ['exact','noHour'])stats.push(run(g,n,a,b,6,tag))
}
for(let a=l;a+30*day<=h;a+=day)for(const n of ['EB','V','J','EJ','EV'])roll.push(run('30d',n,a,a+30*day));
table('single',isolated);table('costs',stats);table('rolling',roll);
console.log('PASS diagnostic',isolated.length,'opportunities',stats.length,'cases',roll.length,'windows')
