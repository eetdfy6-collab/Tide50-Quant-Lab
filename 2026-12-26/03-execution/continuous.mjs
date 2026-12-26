import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {simulate} from './link/engine.mjs';
import {cn,begin,until,unseen,DAY,home,date} from './link/inputs.mjs';
const prefix=unseen?'isolated':'continuous',save=process.argv.includes('--save'),out=path.resolve(home,'..','..','out');
const stats=[],orders=[],days={},group=unseen?'hold':'hist';
const records=fs.readFileSync(path.join(out,group+'-stats.csv'),'utf8').trim().split(/\r?\n/).slice(1).map(r=>r.split(','));
const windows=[['all',begin,until]];
for(let l=begin;l<until;){
 const h=l+new Date(Date.UTC(+cn(l).slice(0,4),+cn(l).slice(5,7),0)).getUTCDate()*DAY;
 if(h<=until)windows.push([cn(l).slice(0,7),l,h]);l=h;
}
if(!unseen)windows.push(['dev',date('06-01'),until]);
for(const [period,l,h] of windows)for(const [fee,slip,delay] of (period==='all'||period==='dev'?[[5,6,1],[10,12,1],[5,6,3],[6,6,1],[6,12,1]]:[[5,6,1],[10,12,1]])){
 for(const name of (period==='all'||period==='dev'?['A','AS','AP','C','L','E','H','A0','C0','L0','H0']:['A','C','L','H'])){
  const id=name[0]==='A'&&name.length>1&&!name.endsWith('0')?name:name[0]==='A'?'B':name[0];
  const {stat:r,trades:a,dayEq}=simulate(id,l,h,100,fee,slip,delay,{withoutShort:name.endsWith('0')});
  assert(!r.breach);
  const k=[prefix,period,name,fee,slip,delay].join('_');
  if((period==='dev'||unseen&&period==='all')&&!name.endsWith('0')&&name!=='H'){
   const key=[group,unseen?'joint':'full',100,name,fee,slip,delay].join('_'),b=records.find(z=>z[0]===key);
   assert(b&&+b[10]===r.n&&+b[11]===r.w&&Math.abs(+b[13]-r.net)<1e-6&&Math.abs(+b[15]-r.dd)<1e-6,key);
  }
  const used=new Set();let wait=0;
  for(const p of a){
   assert(p.origin<=p.signal&&p.in>p.signal&&p.setup>=l&&p.out<=h);
   assert(p.margin<=p.before*.05+1e-6&&Math.abs(p.notional-p.margin*100)<1e-6&&p.goal>=4&&p.goal>=p.margin*.8-1e-8);
   if(p.why==='TP')assert(p.net>=p.goal);
   if(name.endsWith('0'))assert(p.s!=='BTCUSDT'||p.d>0);
   if(p.kind==='wait')wait+=p.net;
   if(id==='H'){
    assert(!used.has(p.s+p.origin));used.add(p.s+p.origin);
    if(p.kind!=='wait'&&p.origin===p.signal)assert(p.d*(p.m0/p.ref-1)<=-.0022);
   }
   orders.push({key:k,s:p.s,d:p.d,kind:p.kind,setup:cn(p.setup),original:cn(p.origin),signal:cn(p.signal),entryTime:cn(p.in),exitTime:cn(p.out),entryMs:p.in,exitMs:p.out,reason:p.why,before:p.before,margin:p.margin,N:p.notional,q:p.q,entry:p.entry,exit:p.exit,goal:p.goal,gross:p.gross,fee:p.fee,slip:p.slip,fund:p.funding,net:p.net,other:p.other});
  }
  days[k]=dayEq;
  stats.push({key:k,period,id:name,lev:100,fee,slip,delay,from:cn(l),to:cn(h),n:r.n,w:r.w,wr:r.wr,net:r.net,end:100+r.net,dd:r.dd,min:r.low,avg:r.avg,raw:r.raw,fees:r.fees,slippage:r.slip,fund:r.funding,reb60:100+r.net+r.fees*.60,reb65:100+r.net+r.fees*.65,exposure:r.held,active:r.tps,minActive:r.minTake,btcNet:wait,denied:r.denied});
  if(period==='all'&&fee===5&&delay===1)console.log(name,r.n,r.w,r.net.toFixed(2),r.dd.toFixed(2),wait.toFixed(2));
 }
}
function put(k,b){
 const file=path.join(out,prefix+'-'+k);
 if(save&&!fs.existsSync(file))fs.writeFileSync(file,b,{flag:'wx'});
 assert(fs.readFileSync(file).equals(Buffer.from(b)),k);
}
for(const [kind,list] of [['stats',stats],['orders',orders]]){
 const ks=Object.keys(list[0]);put(kind+'.csv','\ufeff'+[ks.join(','),...list.map(o=>ks.map(k=>typeof o[k]==='number'?+o[k].toFixed(9):o[k]??'').join(','))].join('\r\n')+'\r\n');
}
put('daily.json',JSON.stringify(days)+'\n');console.log('PASS',prefix,stats.length,orders.length);
