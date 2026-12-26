import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {simulate} from './engine.mjs';
import {plans,shortFrames,sig} from './variants.mjs';
import {x,home,cn,begin,until,date,DAY,Q,H,M,from,test,march,reserve,may,lots} from './inputs.mjs';
const lev=+process.argv.find(s=>['30','100'].includes(s));assert(lev);
const section=may?'may':reserve?'fresh':test?(march?'march':'april'):'hist';
const load=n=>fs.readFileSync(path.join(home,n),'utf8').trim().split(/\r?\n/).slice(1).map(z=>z.split(','));
const previous=reserve?[]:load('archive/checked-'+section+'-stats.csv');
const oldLedger=reserve?[]:load('archive/checked-'+section+'-orders.csv');
const cases=may?[[ 'holdout',begin,until ]]:reserve?[['joint',begin,until],['jan',begin,date('02-01')],['feb',date('02-01'),until]]:test?[['holdout',begin,until]]:[['full',begin,until],['six',begin,date('12-01')],['early',begin,date('10-01')],['late',date('10-01'),until]];
const rows=[],book=[],daily={};let ctr=0,matched=0;
for(const [period,lo,hi] of cases)for(const [fee,slip,delay] of [[5,6,1],[10,12,1],[5,6,3],[6,6,1],[6,12,1]])for(const [model,id] of Object.entries(plans)){
 const {stat:r,trades,dayEq}=simulate(id,lo,hi,lev,fee,slip,delay,{ladder:model==='F'});
 const k=[section,period,lev,model,fee,slip,delay].join('_');
 if(model==='A'){
  const copy=simulate('N',lo,hi,lev,fee,slip,delay);
  assert.deepEqual(trades,copy.trades);assert.deepEqual(dayEq,copy.dayEq);
  assert.equal(r.dd,copy.stat.dd);assert.equal(r.n,copy.stat.n);
 }else{
  const seen=new Set();
  for(const z of trades){const key=z.s+z.setup;assert(!seen.has(key));seen.add(key)}
 }
 if(!reserve&&['A','B'].includes(model)&&!['early','late'].includes(period)){
  const pid=[section,period,lev,model==='A'?'pull':'base',fee,slip,delay].join('_');
  const p=previous.find(z=>z[0]===pid),orders=oldLedger.filter(z=>z[0]===pid);
  assert(p&&r.n===+p[8]&&r.w===+p[9]&&Math.abs(100+r.net-p[11])<1e-5&&Math.abs(r.dd-p[14])<1e-5,pid);
  assert.equal(r.n,orders.length);
  for(const [j,z] of orders.entries()){
   const a=trades[j];assert(a.s===z[1]&&cn(a.in)===z[5]&&cn(a.out)===z[6]&&a.why===z[18]&&Math.abs(a.net-z[17])<1e-5);matched++;
  }
  ctr++;
 }
 const mo={},margins=[];let under=0,holds=0,cts=0,retests=0;
 for(const p of trades){
  assert(p.in>p.signal&&p.signal>=p.setup&&p.setup>=lo&&p.out>=p.in&&p.out<=hi);
  assert(Math.abs(p.margin*lev-p.notional)<1e-6&&p.margin<=p.before*.05+1e-7);
  assert(p.before*.05-p.margin<lots[p.s].step*p.entry/lev+1e-6);
  assert(Math.abs(p.net-p.gross+p.slip+p.fee-p.funding)<1e-6);
  if(p.why==='TP'||p.why==='LOCK')assert(p.net>=4&&p.net>=.80*p.margin-1e-7);
  if(p.why==='UNDER')under++;
  if(p.why==='LOCK')holds++;
  if(p.kind==='continue'){cts++;assert.equal(p.signal-p.setup,10*M)}
  if(p.kind==='retest5'){retests++;assert((p.signal-p.setup)%300000===0)}
  const mm=cn(p.in).slice(0,7);mo[mm]=(mo[mm]||0)+1;margins.push(p.margin);
  book.push({k,asset:p.s,d:p.d,setup:cn(p.setup),signal:cn(p.signal),entryTime:cn(p.in),exitTime:cn(p.out),kind:p.kind,before:p.before,margin:p.margin,notional:p.notional,entry:p.entry,exit:p.exit,q:p.q,gross:p.gross,fee:p.fee,slip:p.slip,fund:p.funding,net:p.net,goal:p.goal,reason:p.why,other:p.other});
 }
 daily[k]=dayEq;
 const eq=v=>r.breach?null:100+r.net+r.fees*v;
 const z={k,section,period,lev,model,fee,slip,delay,from:cn(lo),to:cn(hi),n:r.n,w:r.w,wr:r.wr,eq:eq(0),eq60:eq(.60),eq65:eq(.65),dd:r.dd,low:r.low,streak:r.streak,feeCost:r.fees,slipCost:r.slip,fund:r.funding,net:r.net,avg:r.avg,exposure:r.exposure,tps:r.tps,minTp:r.minTake,under,holds,cts,retests,maxMonth:Math.max(0,...Object.values(mo)),riskStop:r.breach?.at};
 rows.push(z);
 if(fee===5&&delay===1&&period===cases[0][0])console.log(section,lev,model,r.n,r.w,eq(0)?.toFixed(2)??'STOP',r.dd.toFixed(2),cts,retests,under)
}
const prefix='step2/'+section+lev;
function store(n,s){
 const f=path.join(home,prefix+n);
 if(process.argv.includes('--save')&&!fs.existsSync(f))fs.writeFileSync(f,s,{flag:'wx'});
 assert.equal(createHash('sha256').update(fs.readFileSync(f)).digest('hex'),createHash('sha256').update(s).digest('hex'));
}
for(const [n,list] of [['-stats.csv',rows],['-orders.csv',book]]){
 const cols=Object.keys(list[0]);
 store(n,'\ufeff'+[cols.join(','),...list.map(z=>cols.map(k=>typeof z[k]==='number'?+z[k].toFixed(9):z[k]??'').join(','))].join('\r\n')+'\r\n')
}
store('-daily.json',JSON.stringify(daily)+'\n');
console.log('PASS',prefix,rows.length,book.length,'controls',ctr,'matched',matched);
