import {simulate} from './src/engine.mjs';
import {begin,until,group as g,cn,DAY,M,x,lots} from './src/inputs.mjs';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {fileURLToPath} from 'node:url';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
const save=process.argv.includes('--save'),probe=process.argv.includes('--probe');
const independent=Object.hasOwn({continuous:1,isolated:1,fresh:1},g);
const data=(name)=>fs.readFileSync('base/out/'+g+'-'+name+'.csv','utf8').trim().split(/\r?\n/).slice(1).map(s=>s.split(','));
const ref=new Map(),control=new Map();
if(independent){
 for(const z of data('stats'))ref.set(z[0],z);
 for(const z of data('orders')){if(!control.has(z[0]))control.set(z[0],[]);control.get(z[0]).push(z)}
}
const setups={A:'B',L:'L',LV:'LV',G:'L',W:'L',P:'L',PW:'L',PJ:'JX',PV:'LV',PR:'LV',F:'L',E:'L',FE:'L',PF:'L',PE:'L',PFE:'L'};
const conditions={base:[5,6,1,2,'tick'],double:[10,12,1,4,'tick'],late:[5,6,3,2,'tick'],equal:[5,6,1,5,'tick'],strict:[5,6,1,2,'strict'],touch:[5,6,1,2,'touch'],noBTC:[5,6,1,2,'tick']};
function run(n,mode,l,h){
 const [f,s,d,maker,rule]=conditions[mode];
 return simulate(setups[n],l,h,100,f,s,d,{passive:n.startsWith('P'),range:n==='PR',tight:n==='G',turn:['PW','W'].includes(n),noFast:n.includes('F'),noEth:n.includes('E'),withoutShort:mode==='noBTC',maker,rule});
}
const csv=(n,a)=>{
 const k=Object.keys(a[0]),fmt=x=>typeof x==='number'?+x.toFixed(9):x??'';
 put(n+'.csv','\ufeff'+[k.join(','),...a.map(r=>k.map(i=>fmt(r[i])).join(','))].join('\r\n')+'\r\n');
};
function put(file,b){
 if(!fs.existsSync('out')&&save)fs.mkdirSync('out');
 const f='out/'+g+'-'+file;
 if(save&&!fs.existsSync(f))fs.writeFileSync(f,b,{flag:'wx'});
 assert(fs.readFileSync(f).equals(Buffer.from(b)),f);
}
const stats=[],orders=[],book=[],daily={},wins=[];
const trials=[['all',begin,until]];
if(g==='joined')for(let l=begin;l<until;){
 const h=l+new Date(Date.UTC(+cn(l).slice(0,4),+cn(l).slice(5,7),0)).getUTCDate()*DAY;
 if(h<=until)trials.push([cn(l).slice(0,7),l,h]);l=h;
}
let compared=0,sequences=0;
for(const [period,l,h] of trials){
 for(const mode of (probe?['base']:period==='all'?Object.keys(conditions):['base','double'])){
  const [f,s,d,maker,rule]=conditions[mode];
  for(const n of Object.keys(setups)){
   if(!n.startsWith('P')&&['strict','touch','equal'].includes(mode))continue;
   const {stat:z,trades:a,dayEq,placed,outOfTape,makerOrders,skipped}=run(n,mode,l,h);
   const k=[g,period,n,mode].join('_'),old=[g,period,n,f,s,d].join('_');
   assert(!z.breach,JSON.stringify({k,breach:z.breach}));
   if(independent&&['A','L','LV'].includes(n)&&mode!=='noBTC'){
    assert(ref.has(old));const b=ref.get(old),list=control.get(old)||[];
    assert(z.n===+b[10]&&list.length===z.n&&z.w===+b[11]&&Math.abs(z.net-b[13])<1e-6&&Math.abs(z.dd-b[15])<1e-6,old);
    for(const [j,p] of a.entries()){
     const o=list[j];
     assert(p.s===o[1]&&p.d===+o[2]&&p.in===+o[9]&&p.out===+o[10]&&p.why===o[11]&&Math.abs(p.net-o[25])<1e-6,old);
     compared++;
    }
    sequences++;
   }
   let passive=0,fast=0,sl15=0,side=0,ws=0,nsl=0;
   for(const p of a){
    const r=lots[p.s],ordinary=!['range','wait'].includes(p.kind);
    assert(p.setup>=l&&p.setup<=p.origin&&p.origin<=p.signal&&p.signal+d*M<=p.in&&p.in<=p.out&&p.out<=h);
    assert(p.margin<=p.before*.05+1e-7&&p.before*.05-p.margin<r.step*p.entry/100+1e-6);
    assert(Math.abs(p.notional-p.margin*100)<1e-6&&Math.abs(p.goal-Math.max(4,.8*p.margin))<1e-7);
    assert(Math.abs(p.net-p.gross+p.fee+p.slip-p.funding)<1e-5&&Math.abs(p.entryFee-p.notional*(p.passive?maker:f)/10000)<1e-7);
    if(p.why==='TP')assert(p.net>=p.goal);
    if(p.why==='SL'){nsl++;if(p.out-p.in<=15*M)sl15++}
    if(p.kind==='fast')fast++;
    if(p.second)assert(p.quiet&&p.expected>=p.goal&&p.volratio<1&&p.firstBounce<p.signal&&p.setup<p.firstBounce);
    if(p.s==='ETHUSDT'&&p.d<0){assert(!n.includes('E'));side++}
    if(p.s==='BTCUSDT'&&p.d<0){assert(mode!=='noBTC');ws++}
    if(n.includes('F'))assert(p.kind!=='fast');
    if(n==='G'&&ordinary)assert(p.d*(p.entry*(1+p.d*f/1e4)/p.ref-1)<=-.0022);
    if((n==='W'||n==='PW')&&ordinary){const b=x[p.s].m.get(p.in-M);assert(p.d*(b[4]-b[1])>0)}
    assert(!!p.passive===(n.startsWith('P')&&(ordinary||n==='PR'&&p.kind==='range')));
    if(p.passive){
     passive++;const print=x[p.s].tick.get(p.in),limit=p.entry;
     assert(p.d*(print[1]-limit)>=r.tick-1e-7&&print[5]>0&&p.in<p.signal+(n==='PJ'?15:5)*M);
     assert(p.d*(limit-print[p.d>0?3:2])+1e-8>=(rule==='touch'?0:rule==='strict'?Math.max(r.tick,.0005*limit):r.tick));
     if(ordinary)assert(p.d*(limit/p.ref-1)<=-.0022+1e-9);
    }
    assert(p.stop>0&&p.d*(p.entry-p.stop)>0);
    orders.push({key:k,s:p.s,d:p.d,kind:p.kind,setup:cn(p.setup),origin:cn(p.origin),signal:cn(p.signal),opened:cn(p.in),closed:cn(p.out),in:p.in,out:p.out,reason:p.why,before:p.before,margin:p.margin,N:p.notional,q:p.q,reference:p.ref,mark:p.m0,quote:p.quote,maker:+p.passive,entry:p.entry,exit:p.exit,sl:p.stop,tp:p.take,goal:p.goal,raw:p.gross,entryFee:p.entryFee,fee:p.fee,slip:p.slip,fund:p.funding,net:p.net,other:p.other,second:+p.second,paidBp:ordinary?-p.d*(p.entry*(1+p.d*(p.passive?maker:f)/10000)/p.ref-1)*10000:''});
   }
   assert(passive===[...placed.values()].filter(r=>r.fill!==null).length);
   if(period==='all'){
    daily[k]=dayEq;
    for(const r of placed.values())book.push({key:k,s:r.s,d:r.d,kind:r.kind,signal:cn(r.signal),first:cn(r.first),last:cn(r.last),tries:r.tries,limit:r.limit,fill:r.fill===null?'':cn(r.fill),bestPenBp:r.maxPen});
   }
   stats.push({key:k,g,period,n,mode,lo:z.lo,hi:z.hi,feeBp:f,slipBp:s,delay:d,makerBp:maker,rule,trades:z.n,wins:z.w,wr:z.wr,net:z.net,end:100+z.net,dd:z.dd,low:z.low,mean:z.avg,raw:z.raw,fees:z.fees,slip:z.slip,fund:z.funding,reb60:100+z.net+.60*z.fees,reb65:100+z.net+.65*z.fees,exposed:z.held,same:z.collisions,streak:z.streak,tp:z.tps,minTP:z.minTake,nsl,sl15,requests:placed.size,filled:passive,missed:placed.size-passive,attempts:makerOrders,skipped,fast,ethShort:side,btcShort:ws,outOfTape,minHead:z.minHead,denied:z.denied});
   if(period==='all'&&mode==='base')console.log(g,n,z.n,z.w,z.net.toFixed(2),z.dd.toFixed(2),passive,placed.size);
  }
 }
}
if(!probe){
 csv('stats',stats);csv('orders',orders);csv('limits',book);put('daily.json',JSON.stringify(daily)+'\n');
 console.log('PASS CORE',g,stats.length,orders.length,'control',sequences,compared);
 if(g==='joined'){
  for(const n of Object.keys(setups)){
   for(let l=begin;l+15*DAY<=until;l+=DAY){
    const {stat:r}=run(n,'base',l,l+15*DAY);assert(!r.breach);
    wins.push({n,start:cn(l),trades:r.n,w:r.w,net:r.net,dd:r.dd,low:r.low});
   }
   console.log('15D',n,wins.length);
  }
  csv('windows',wins);console.log('PASS WINDOWS',wins.length);
  await import('./thin.mjs');
 }
}
