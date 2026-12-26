import {M,Q,H,FIVE,cn,begin,until,hold,seven,raw,sweep,times,checks,inspect,features,filter,candidates,key} from './flow.mjs';
import {simulate} from './lab/src/flow-engine.mjs';
import {table,save} from './lab/case.mjs';
import fs from 'node:fs';
import assert from 'node:assert/strict';
const dt=s=>Date.parse(s+'T00:00:00+08:00'),day=24*H,prefix=hold?'hold':'history';
const stats=[],orders=[],days={},groups=[],fits=[];
const labels=['EB','V','F','A','G','O','I','J','S','SJ','EJ','T','ES'];
const baseNames=['EB','V','S','ES'],main=['EB','V','J','EJ','S','T','SJ'];
const scenarios=['base','double','late','lag','cheap'];
const old=fs.readFileSync('baseline/'+prefix+'-orders.csv','utf8').trim().split(/\r?\n/).map(r=>r.split(','));
let matched=0,verified=0;
const near=(a,b)=>assert(Math.abs(a-b)<1e-6,[a,b]);const sum=v=>v.reduce((a,b)=>a+b.net,0);
function trial(p,g,n,m,l,h,prior=null){
 assert(l>=begin&&h<=until&&l%Q===0&&h%Q===0);
 const id=[p,g,n,m].join('_'),lag=+(m==='lag'),k=m==='double'?2:1;
 const wave=!['EB','T'].includes(n),solo=wave&&!['EJ','ES'].includes(n);
 const label=n==='EJ'?'J':n==='ES'?'S':n;
 const pick=!wave?null:p==='price'?(label==='S'?sweep:raw):filter[p][lag][label];
 const trendOK=n==='T'?(s,t,d)=>{const u=inspect(p,s,t,d,lag);return u&&u.ok&&u.T}:undefined;
 const config={model:'C',turn:true,maker:2*k,rule:'tick',E:true,B:true,wave,solo,volume:true,pick,trendOK};
 const {stat:r,trades:a,dayEq,outOfTape}=simulate('L',l,h,100,5*k,m==='cheap'?1:6*k,m==='late'?3:1,config);
 assert(!r.breach&&r.minHead>0,id);
 if(prior&&['EB','V'].includes(n)&&m==='base'){
  const v=old.filter(q=>q[0]===prior+'_'+n+'_base');
  assert(v.length===a.length,[id,v.length,a.length]);verified++;
  a.forEach((z,i)=>{const b=Object.fromEntries(old[0].map((c,j)=>[c,v[i][j]]));assert(z.in===+b.in&&z.out===+b.out&&z.why===b.reason&&z.s===b.s);near(z.net,b.net);matched++})
 }
 const ranges=a.filter(t=>t.kind==='range'),norm=a.filter(t=>t.kind!=='range');
 if(solo)assert(!norm.length);if(m==='base')days[id]=dayEq;
 for(const z of a){
  const v=p!=='price'?inspect(p,z.s,z.signal,z.d,lag):null;
  const c=z.kind==='range'?candidates.get(key(z.s,z.signal)):null;
  if(v)assert(v.end<=z.signal&&v.end<=z.in-lag*times.get(p).step);
  if(c){
   assert(c.code.L===z.d&&c.ratio>=1&&z.signal+M<=z.in&&z.in<z.signal+FIVE);
   if(['S','SJ'].includes(label))assert(c.box.crossed);
   if(!['S','V'].includes(label))assert(v?.ok&&v[label==='SJ'?'J':label]);
  }
  if(n==='T')assert(v?.ok&&v.T);
  near(z.goal,Math.max(4,.8*z.margin));near(z.notional,z.margin*100);near(z.net,z.gross-z.fee-z.slip+z.funding);
  assert(z.margin<=z.before*.05+1e-7&&z.in>=l&&z.out<=h&&z.out>z.in);
  if(z.why==='TP')assert(z.net>=z.goal);
  orders.push({key:id,s:z.s,d:z.d,type:z.kind,signal:z.signal,opened:cn(z.in),closed:cn(z.out),in:z.in,out:z.out,reason:z.why,equity:z.before,margin:z.margin,N:z.notional,q:z.q,entry:z.entry,exit:z.exit,fee:z.fee,fund:z.funding,net:z.net,goal:z.goal,other:z.other,maker:+!!z.passive,reserved:z.reserved,gross:z.gross,slip:z.slip,stop:z.stop,take:z.take,edge:z.edge,sweep:c?+c.box.crossed:null,ratio:c?.ratio,asof:v?.closed,buy:v?.buy,sell:v?.sell,delta:v?.delta,cvd:v?.cvd,oi:v?.oi,chg:v?.chg,ok:v?.ok});
 }
 stats.push({key:id,p,g,n,m,start:cn(l),end:cn(h),count:r.n,w:r.w,wr:r.wr,net:r.net,balance:r.net+100,low:r.low,dd:r.dd,avg:r.avg,held:r.held,same:r.collisions,gross:r.raw,fee:r.fees,slip:r.slip,fund:r.funding,reb65:r.net+100+.65*r.fees,range:ranges.length,rangeNet:sum(ranges),old:norm.length,oldNet:sum(norm),tp:r.tps,minTP:r.minTake,sl:a.filter(z=>z.why==='SL').length,streak:r.streak,worst:a.length?Math.min(...a.map(z=>z.net)):null,offTape:outOfTape});
}
function group(p,g,l,h,ns,ms,prior=null){
 groups.push({p,g,start:cn(l),end:cn(h),variants:ns.length,cases:ns.length*ms.length});
 for(const n of ns)for(const m of ms)trial(p,g,n,m,l,h,prior);
 console.log('PASS',p,g,stats.filter(v=>v.p===p&&v.g===g&&v.m==='base').map(x=>x.n+' '+x.count+' '+x.net.toFixed(2)).join(' / '));
}
if(!hold){
 table('coverage',checks);table('features',features);
 for(const [p,{start,stop,step}] of times){
  const l=Math.ceil(start/Q)*Q,h=Math.floor(stop/Q)*Q;
  const cut=Math.floor((l+(seven-l)*2/3)/Q)*Q;
  const key=p==='1H',six=p==='4H';
  assert(l<cut&&cut<seven&&h>seven);
  group(p,'early',l,cut,labels,key?scenarios:['base']);
  group(p,'test',cut,seven,labels,key?scenarios:['base']);
  group(p,'pool',l,seven,labels,key||six?scenarios:['base','lag']);
  group(p,'seven',seven,h,labels,key||p==='5m'?scenarios:['base'],'new');
  if(key||six)group(p,'all',l,h,main,['base']);
 }
 group('price','dev',begin,dt('2026-01-01'),baseNames,['base','double','late','cheap'],'dev');
 group('price','check',dt('2026-01-01'),dt('2026-12-01'),baseNames,['base','double','late','cheap'],'check');
 group('price','new',seven,until,baseNames,['base'],'new');
}else group('price','hold',begin,until,baseNames,['base','double','late','cheap'],'hold');
table(prefix+'-stats',stats);table(prefix+'-orders',orders);table(prefix+'-groups',groups);
save(prefix+'-days.json',JSON.stringify(days));
console.log('PASS replay',prefix,stats.length,orders.length,'matched',verified,matched);
