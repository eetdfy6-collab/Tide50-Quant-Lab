import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {simulate} from './sim/engine.mjs';
import {plans,candidates} from './confirm.mjs';
import {pairs,begin,until,date,cn,unseen,nov,fresh,may,march,reserve,test,home,lots,DAY,H,M,Q,x} from './sim/inputs.mjs';
const g=unseen?'hold':nov?'nov':fresh?'new':may?'may':reserve?'fresh':march?'march':test?'april':'hist';
const dir=path.resolve(home,'..','..','out'),save=process.argv.includes('--save');
if(!fs.existsSync(dir)&&save)fs.mkdirSync(dir,{recursive:true});
const source=n=>!unseen?fs.readFileSync(path.join(home,'..','out2',g+'-'+n+'.csv'),'utf8').trim().split(/\r?\n/).slice(1).map(r=>r.split(',')):[];
const ref=source('orders'),summ=source('stats');
const segments=g==='hist'?[['full',begin,until],['six',begin,date('12-01')]]:[[g==='fresh'||unseen?'joint':'holdout',begin,until]];
if(g==='hist'||g==='fresh'||unseen){
 let t=begin;
 while(t<until){
  const next=t+new Date(Date.UTC(+cn(t).slice(0,4),+cn(t).slice(5,7),0)).getUTCDate()*DAY;
  if(next<=until)segments.push(['m'+cn(t).slice(5,7),t,next]);t=next;
 }
}
const costs=[[5,6,1],[10,12,1],[5,6,3],[6,6,1],[6,12,1]];
const stats=[],orders=[],daily={},windows=[];let matched=0,controls=0;
const take=(id,l,r,f=5,s=6,d=1)=>simulate(id==='A'?'B':id,l,r,100,f,s,d);
const sum=(a,key)=>a.reduce((z,p)=>z+p[key],0);
function put(name,b){
 const p=path.join(dir,g+'-'+name);
 if(save&&!fs.existsSync(p))fs.writeFileSync(p,b,{flag:'wx'});
 assert(fs.readFileSync(p).equals(Buffer.from(b)),p);
}
function csv(name,list){
 const cols=Object.keys(list[0]);
 put(name+'.csv','\ufeff'+[cols.join(','),...list.map(z=>cols.map(k=>typeof z[k]==='number'?+z[k].toFixed(9):z[k]??'').join(','))].join('\r\n')+'\r\n');
}
for(const [period,l,h] of segments)for(const [fee,slip,delay] of (period.startsWith('m')?costs.slice(0,2):costs))for(const id of plans){
 const {stat:r,trades:a,dayEq,counts:u}=take(id,l,h,fee,slip,delay);
 const key=[g,period,100,id,fee,slip,delay].join('_');
 const orig=summ.find(z=>z[0]===key);
 if(orig){
  assert(['A','S','AS'].includes(id));const old=ref.filter(z=>z[0]===key);
  assert.equal(old.length,a.length);assert.equal(r.w,+orig[11]);assert(Math.abs(r.net-orig[13])<1e-6&&Math.abs(r.dd-orig[15])<1e-6);
  for(const [j,p] of [...a].sort((u,v)=>u.in-v.in).entries()){
   const b=old[j];assert(p.s===b[1]&&p.d===+b[2]&&p.in===+b[8]&&p.out===+b[9]&&p.why===b[10]&&Math.abs(p.net-b[25])<1e-6,key);
   matched++;
  }
  controls++;
 }else if(!unseen&&['A','S','AS'].includes(id)&&(!period.startsWith('m')||fee===5))throw Error(key);
 assert(r.lev===100&&!r.breach,key);
 assert(id!=='U'||r.collisions===0);
 const rs=a.filter(p=>p.kind==='range'),btc=a.filter(p=>p.kind==='wait');
 for(const p of a){
  assert(p.origin<=p.signal&&p.signal>=p.setup&&p.in>=p.signal+delay*M&&p.setup>=l&&p.out>=p.in&&p.out<=h);
  assert(Math.abs(p.margin*100-p.notional)<1e-6&&p.margin<=p.before*.05+1e-7&&p.before*.05-p.margin<lots[p.s].step*p.entry/100+1e-6);
  assert([0,1].includes(p.other)&&Math.abs(p.net-p.gross+p.slip+p.fee-p.funding)<1e-6&&p.goal>=4&&p.goal>=.8*p.margin-1e-7);
  if(p.why==='TP')assert(p.net>=p.goal);
  if((p.kind==='range'&&id.includes('P'))||(p.kind!=='range'&&p.kind!=='wait'&&id.startsWith('C')))assert(p.signal-p.origin===Q);
  if(p.kind!=='range'&&p.kind!=='wait'&&id.startsWith('L'))assert(p.d*(p.m0/p.ref-1)<=-.0022);
  if(p.kind==='range')assert(p.expected>=p.goal&&p.box.crossed&&p.er<.30);
  if(p.kind==='wait')assert(p.s==='BTCUSDT'&&p.d===-1);
  orders.push({key,s:p.s,d:p.d,kind:p.kind,setup:cn(p.setup),original:cn(p.origin),signal:cn(p.signal),entryTime:cn(p.in),exitTime:cn(p.out),entryMs:p.in,exitMs:p.out,reason:p.why,reference:p.ref,mark:p.m0,before:p.before,margin:p.margin,N:p.notional,q:p.q,entry:p.entry,exit:p.exit,stop:p.stop,take:p.take,goal:p.goal,gross:p.gross,fee:p.fee,slip:p.slip,fund:p.funding,net:p.net,er:p.er,other:p.other,volume:p.rv});
 }
 daily[key]=dayEq;
 const z={key,g,period,lev:100,id,fee,slip,delay,from:cn(l),to:cn(h),n:r.n,w:r.w,wr:r.wr,net:r.net,end:100+r.net,dd:r.dd,min:r.low,avg:r.avg,raw:r.raw,fees:r.fees,slippage:r.slip,fund:r.funding,reb60:100+r.net+r.fees*.60,reb65:100+r.net+r.fees*.65,exposure:r.held,same:r.collisions,lossStreak:r.streak,active:r.tps,minActive:r.minTake,blocked:r.blocked,denied:r.denied,rangeN:rs.length,rangeNet:sum(rs,'net'),btcN:btc.length,btcNet:sum(btc,'net'),bestRemoved:r.bestDayRemoved,under4:a.filter(p=>p.why==='TP'&&p.net<4).length,sl15:a.filter(p=>p.why==='SL'&&p.out-p.in<=15*M).length,slTotal:a.filter(p=>p.why==='SL').length};
 stats.push(z);
 if(fee===5&&delay===1&&period===segments[0][0])console.log(g,id,r.n,r.w,r.net.toFixed(2),r.dd.toFixed(2),'wait',btc.length,z.btcNet.toFixed(2),'range',rs.length,z.rangeNet.toFixed(2));
}
csv('stats',stats);csv('orders',orders);csv('confirm',candidates);put('daily.json',JSON.stringify(daily)+'\n');
console.log('PASS',g,stats.length,orders.length,'controls',controls,matched);
for(let l=begin;l+15*DAY<=until;l+=DAY)for(const id of ['A','AS','AP','C','CP','L','LP','U','E']){
 const {stat:r}=take(id,l,l+15*DAY);
 assert(!r.breach);
 windows.push({g,id,start:cn(l),n:r.n,w:r.w,net:r.net,dd:r.dd,low:r.low});
}
csv('15d',windows);console.log('PASS 15d',g,windows.length);
