import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {simulate} from './engine.mjs';
import {pairs,begin,until,date,cn,fresh,may,march,reserve,test,home,lots,DAY,H,M} from './inputs.mjs';
import {nov} from './inputs.mjs';
const group=nov?'nov':fresh?'new':may?'may':reserve?'fresh':march?'march':test?'april':'hist',lev=100;
const dir=path.resolve(home,'..','out2'),save=process.argv.includes('--save');
if(!fs.existsSync(dir)&&save)fs.mkdirSync(dir,{recursive:true});
const archive=fresh?[]:fs.readFileSync(path.join(home,'step2',group+'100-orders.csv'),'utf8').trim().split(/\r?\n/).slice(1).map(a=>a.split(','));
const segments=group==='hist'?[['full',begin,until],['six',begin,date('12-01')]]:[[group==='fresh'?'joint':'holdout',begin,until]];
const models=['A','T','S','AT','AS','W','AW'];
if(group==='hist'||group==='fresh'){
 for(let m=(group==='hist'?6:1);m<=(group==='hist'?11:2);m++){
  const t=i=>date(String(i).padStart(2,'0')+'-01');
  segments.push(['m'+String(m).padStart(2,'0'),t(m),t(m+1)]);
 }
}
const stats=[],book=[],days={},win=[];let checked=0;
const sum=(l,k)=>l.reduce((a,p)=>a+p[k],0);
const run=(id,l,h,fee,slip,delay)=>simulate(id==='A'?'B':id.replace('W','S'),l,h,100,fee,slip,delay,{wick:id.endsWith('W')});
for(const [period,lo,hi] of segments)for(const [fee,slip,delay] of [[5,6,1],[10,12,1],[5,6,3],[6,6,1],[6,12,1]])for(const id of (period.startsWith('m')||nov?models:['A','S','AS','W','AW'])){
 if(period.startsWith('m')&&!(fee===5&&delay===1))continue;
 const {stat:r,trades:t,dayEq,counts:u}=run(id,lo,hi,fee,slip,delay);
 const key=[group,period,lev,id,fee,slip,delay].join('_');
 assert.equal(r.lev,100);
 if(period.startsWith('m')&&!(fee===5&&delay===1))continue;
 if(!fresh&&id==='A'&&!period.startsWith('m')){
  const prev=archive.filter(a=>a[0]===key);assert.equal(t.length,prev.length,key);
  for(const [j,p] of t.entries()){
   const q=prev[j];
   assert(q[1]===p.s&&+q[2]===p.d&&cn(p.in)===q[5]&&cn(p.out)===q[6]&&Math.abs(p.net-q[18])<1e-6&&q[20]===p.why,key);
   checked++;
  }
 }
 const ranges=t.filter(p=>p.kind==='range'),last={},reversals=[],repeat=[];
 for(const p of [...t].sort((a,b)=>a.in-b.in)){
  assert(p.in>p.signal&&p.signal>=p.setup&&p.setup>=lo&&p.out>=p.in&&p.out<=hi);
  assert(Math.abs(p.margin*100-p.notional)<1e-6&&p.margin<=p.before*.05+1e-7&&p.before*.05-p.margin<lots[p.s].step*p.entry/100+1e-6);
  assert([0,1].includes(p.other)&&Math.abs(p.net-p.gross+p.slip+p.fee-p.funding)<1e-6);
  if(!['X','Y'].includes(id))assert(p.goal>=4&&p.goal>=.80*p.margin-1e-7);
  if(p.why==='TP')assert(p.net>=p.goal&&p.d*(p.take-p.entry)+1e-7>=2*Math.abs(p.initial??p.stop-p.entry)-lots[p.s].tick-1e-5);
  if(p.box){
   assert(p.er<.30&&p.in-p.signal>=delay*M&&p.in-p.signal<5*M&&p.expected>=p.goal);
   if(['S','AS','W','AW','Y'].includes(id))assert(p.box.crossed);
   if(last[p.s]?.box&&p.in-last[p.s].out<=6*H){
    repeat.push(p);if(p.d!==last[p.s].d)reversals.push(p);
   }
  }
  if(last[p.s])assert(p.in>=last[p.s].out);
  last[p.s]=p;
  book.push({key,asset:p.s,side:p.d,kind:p.kind,setup:cn(p.setup),signal:cn(p.signal),entryTime:cn(p.in),exitTime:cn(p.out),entryMs:p.in,exitMs:p.out,why:p.why,before:p.before,margin:p.margin,N:p.notional,q:p.q,entry:p.entry,exit:p.exit,stop:p.stop,take:p.take,goal:p.goal,estimated:p.expected,gross:p.gross,fee:p.fee,slip:p.slip,funding:p.funding,net:p.net,er:p.er,low:p.box?.bottom,high:p.box?.top,swept:p.box?+p.box.crossed:null,extreme:p.box?.extreme,other:p.other,reversal:+reversals.includes(p)});
 }
 days[key]=dayEq;
 const eq=v=>r.breach?null:100+r.net+v*r.fees;
 const z={key,group,period,lev,id,fee,slip,delay,from:cn(lo),to:cn(hi),n:r.n,w:r.w,wr:r.wr,net:r.net,end:eq(0),dd:r.dd,low:r.low,avg:r.avg,gross:r.raw,cost:r.fees,slippage:r.slip,funding:r.funding,reb60:eq(.6),reb65:eq(.65),exposure:r.held,collisions:r.collisions,streak:r.streak,tp:r.tps,minTp:r.minTake,pf:r.pf,denied:r.denied,nRange:ranges.length,wRange:ranges.filter(x=>x.net>0).length,netRange:sum(ranges,'net'),rawRange:sum(ranges,'gross'),feeRange:sum(ranges,'fee'),slipRange:sum(ranges,'slip'),carryRange:sum(ranges,'funding'),repeat:repeat.length,flip:reversals.length,flipNet:sum(reversals,'net'),setupN:Object.values(u).reduce((a,b)=>a+b,0),...Object.fromEntries(['price','stop','room','goal','friction','busy','opened'].map(k=>[k,u[k]||0])),breach:r.breach?.at};
 stats.push(z);
 if(fee===5&&delay===1&&period===segments[0][0])console.log(group,id,r.n,r.w,r.net?.toFixed(2),r.dd.toFixed(2),'range',z.nRange,z.netRange.toFixed(2),'flip',z.flip,'limit',z.goal);
}
function put(file,b){
 const p=path.join(dir,group+'-'+file);
 if(save&&!fs.existsSync(p))fs.writeFileSync(p,b,{flag:'wx'});
 assert(fs.readFileSync(p).equals(Buffer.from(b)),p);
}
function csv(file,list){
 const keys=Object.keys(list[0]);
 put(file,'\ufeff'+[keys.join(','),...list.map(z=>keys.map(k=>typeof z[k]==='number'?+z[k].toFixed(9):z[k]??'').join(','))].join('\r\n')+'\r\n')
}
csv('stats.csv',stats);csv('orders.csv',book);put('daily.json',JSON.stringify(days)+'\n');
console.log('PASS scenarios',group,stats.length,book.length,checked);
for(let lo=begin;lo+15*DAY<=until;lo+=DAY)for(const id of ['A','W','AW']){
 const {stat:r}=run(id,lo,lo+15*DAY,5,6,1);
 win.push({group,lev,id,start:cn(lo),n:r.n,w:r.w,net:r.net,dd:r.dd,low:r.low,breach:r.breach?.at});
}
csv('15d.csv',win);console.log('PASS windows',group,win.length);
