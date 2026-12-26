import {simulate} from './src/engine.mjs';
import {modes,trace} from './events.mjs';
import {home,extra,unseen,begin,until,cn,DAY,lots,M,H,Q} from './src/inputs.mjs';
import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
const dir=path.resolve(home,'..','..','..','out'),g=extra?'fresh':unseen?'isolated':'continuous';
const save=process.argv.includes('--save');
if(save&&!fs.existsSync(dir))fs.mkdirSync(dir,{recursive:true});
function put(n,b){
 const f=path.join(dir,g+'-'+n);
 if(save&&!fs.existsSync(f))fs.writeFileSync(f,b,{flag:'wx'});
 assert(fs.readFileSync(f).equals(Buffer.from(b)),n);
}
function csv(name,a){
 const keys=Object.keys(a[0]);
 put(name+'.csv','\ufeff'+[keys.join(','),...a.map(z=>keys.map(k=>typeof z[k]==='number'?+z[k].toFixed(9):z[k]??'').join(','))].join('\r\n')+'\r\n');
}
const oldRows=(key,field)=>extra?[]:fs.readFileSync(path.resolve(home,'..','..','out',g+key+field+'.csv'),'utf8').trim().split(/\r?\n/).slice(1).map(z=>z.split(','));
const old=['-','-extra.'].flatMap(k=>oldRows(k,'stats')),oldBook=['-','-extra.'].flatMap(k=>oldRows(k,'orders'));
const costs=[[5,6,1],[10,12,1],[5,6,3],[6,6,1],[6,12,1]],cases=[['all',begin,until]];
for(let l=begin;l<until;){
 const h=l+new Date(Date.UTC(+cn(l).slice(0,4),+cn(l).slice(5,7),0)).getUTCDate()*DAY;
 if(h<=until)cases.push([cn(l).slice(0,7),l,h]);l=h;
}
const rows=[],book=[],days={},wins=[];let count=0,matched=0;
const omit=['L','LR','LV','J','K','JR','B4','H','C'];
const run=(n,l,h,fee=5,slip=6,delay=1)=>simulate(modes[n.replace(/0$/,'')],l,h,100,fee,slip,delay,{withoutShort:n.endsWith('0')});
for(const [period,l,h] of cases)for(const [fee,slip,delay] of (period==='all'?costs:costs.slice(0,2))){
 const variants=Object.keys(modes);
 if(period==='all'&&fee===5&&delay===1)variants.push(...omit.map(z=>z+'0'));
 for(const n of variants){
  const {stat:r,trades:a,dayEq,counts:f}=run(n,l,h,fee,slip,delay);
  const key=[g,period,n,fee,slip,delay].join('_');
  assert(!r.breach&&r.lev===100,key);
  const before=old.find(z=>z[0]===key);
  if(before){
   assert(+before[9]===r.n&&+before[10]===r.w&&Math.abs(+before[12]-r.net)<1e-6&&Math.abs(+before[14]-r.dd)<1e-6,key);
   const b=oldBook.filter(z=>z[0]===key);assert.equal(a.length,b.length);
   for(const [j,p] of a.entries()){
    const o=b[j];assert(p.s===o[1]&&p.d===+o[2]&&p.in===+o[9]&&p.out===+o[10]&&p.why===o[11]&&Math.abs(p.net-o[23])<1e-6,key);matched++;
   }count++;
  }else if(!extra&&period==='all'&&['A','C','L','H'].includes(n))throw Error(key);
  const second=a.filter(z=>z.second),btc=a.filter(z=>z.s==='BTCUSDT'&&z.d<0);
  const sum=sub=>sub.reduce((v,z)=>v+z.net,0);
  for(const p of a){
   assert(p.setup>=l&&p.setup<=p.origin&&p.origin<=p.signal&&p.signal+delay*M<=p.in&&p.in<=p.out&&p.out<=h);
   assert(p.margin<=p.before*.05+1e-7&&Math.abs(p.notional-p.margin*100)<1e-6&&p.before*.05-p.margin<lots[p.s].step*p.entry/100+1e-6);
   assert(p.goal>=4&&p.goal>=p.margin*.8-1e-7&&Math.abs(p.net-p.gross+p.fee+p.slip-p.funding)<1e-5);
   if(p.why==='TP')assert(p.net>=p.goal);
   if(p.second){
    assert(p.setup<p.firstBounce&&p.firstBounce<p.signal&&p.signal<=p.setup+H&&p.in<p.signal+5*M&&p.er<.30&&p.expected>=p.goal&&p.box.crossed);
    if(['V','LV','LV0'].includes(n))assert(p.quiet&&p.volratio<1);
   }
   if(n.endsWith('0'))assert(p.s!=='BTCUSDT'||p.d>0);
   if(!['range','wait'].includes(p.kind)&&['L','LR','LV','B4','J','K','JR'].includes(n.replace(/0$/,''))){
    assert(p.d*(p.m0/p.ref-1)<=-.0022&&p.in<p.signal+(['J','K','JR'].includes(n.replace(/0$/,''))?15:5)*M);
    if(n[0]==='K')assert(p.d*(p.entry*(1+p.d*fee/1e4)/p.ref-1)<=-.0022);
   }
   book.push({key,s:p.s,d:p.d,kind:p.kind,setup:cn(p.setup),origin:cn(p.origin),signal:cn(p.signal),entryTime:cn(p.in),exitTime:cn(p.out),entryMs:p.in,exitMs:p.out,why:p.why,before:p.before,margin:p.margin,N:p.notional,q:p.q,entry:p.entry,exit:p.exit,stop:p.stop,take:p.take,goal:p.goal,gross:p.gross,fee:p.fee,slip:p.slip,fund:p.funding,net:p.net,other:p.other,ref:p.ref,mark:p.m0,second:+p.second,first:p.firstBounce?cn(p.firstBounce):'',volratio:p.volratio,er:p.er});
  }
  days[key]=dayEq;
  const z={key,g,period,id:n,lev:100,fee,slip,delay,from:cn(l),to:cn(h),n:r.n,w:r.w,wr:r.wr,net:r.net,end:100+r.net,dd:r.dd,low:r.low,avg:r.avg,gross:r.raw,fees:r.fees,slippage:r.slip,fund:r.funding,reb60:100+r.net+r.fees*.60,reb65:100+r.net+r.fees*.65,held:r.held,same:r.collisions,streak:r.streak,active:r.tps,minTake:r.minTake,denied:r.denied,n2:second.length,w2:second.filter(p=>p.net>0).length,net2:sum(second),btcN:btc.length,btcNet:sum(btc),sl15:a.filter(p=>p.why==='SL'&&p.out-p.in<=15*M).length,sl:a.filter(p=>p.why==='SL').length,nofit:f.goal??0};
  rows.push(z);
  if(period==='all'&&fee===5&&delay===1)console.log(g,n,r.n,r.w,r.net.toFixed(2),r.dd.toFixed(2),z.n2,z.net2.toFixed(2));
 }
}
csv('stats',rows);csv('orders',book);csv('trace',trace.map(z=>({...z,origin:cn(z.origin),resolved:cn(z.resolved),first:z.first?cn(z.first):''})));put('daily.json',JSON.stringify(days)+'\n');
console.log('PASS core',g,rows.length,book.length,'control',count,matched);
for(let l=begin;l+15*DAY<=until;l+=DAY)for(const n of ['A','L','H','LR','LV','J','K','JR','B4']){
 const {stat:r}=run(n,l,l+15*DAY);assert(!r.breach);
 wins.push({g,id:n,start:cn(l),n:r.n,w:r.w,net:r.net,dd:r.dd,min:r.low});
}
csv('windows',wins);console.log('PASS 15d',g,wins.length);
