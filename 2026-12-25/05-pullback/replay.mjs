import fs from 'node:fs';
import {simulate} from './model.mjs';
import {models} from './rules.mjs';
import {begin,until,march,test,date,cn,lots} from './frozen/inputs.mjs';
import assert from 'node:assert/strict';
const label=march?'march':test?'april':'hist';
const prev=lev=>fs.readFileSync(new URL('frozen/'+label+lev+'-v2-stats.csv',import.meta.url),'utf8').trim().split(/\r?\n/).slice(1).map(r=>r.split(','));
const windows=test?[['holdout',begin,until]]:[['full',begin,until],['six',begin,date('12-01')]];
const out=[],orders=[];
let checks=0;
for (const lev of [30,100]){
 const old=prev(lev);
 for (const [period,a,b] of windows)for(const [fee,slip,lag] of [[5,6,1],[10,12,1],[5,6,3],[6,6,1],[6,12,1]])for(const [model,c] of Object.entries(models)){
  const {stat:r,trades}=simulate(c.id,a,b,lev,fee,slip,lag,c);
  if(model==='base'){
   const v=old.find(z=>z[0]===[lev,period,'J',fee,slip,lag].join('_'));
   assert(v&&r.n===+v[9]&&r.w===+v[10]&&Math.abs(r.dd-v[16])<1e-6&&Math.abs(r.net-v[12])<1e-6);checks++;
  }
  const k=[label,period,lev,model,fee,slip,lag].join('_'),counts={},ms=[];
  for(const p of trades){
   assert(p.in>p.signal&&p.out>p.in&&p.margin<=.05*p.before+1e-7&&Math.abs(p.gross-p.fee-p.slip+p.funding-p.net)<1e-6);
   assert(Math.abs(p.notional-p.margin*lev)<1e-6);
   if(!c.risk)assert(.05*p.before-p.margin<lots[p.s].step*p.entry/lev+1e-7);
   if(['TP','LOCK'].includes(p.why))assert(p.net>=Math.max(4,.8*p.margin)-1e-7);
   if(p.why==='UNDER')assert(p.net<p.goal);
   const mm=cn(p.in).slice(0,7);counts[mm]=(counts[mm]||0)+1;ms.push(p.margin);
   orders.push({k,s:p.s,dir:p.d,setup:cn(p.setup),signal:cn(p.signal),entryTime:cn(p.in),exitTime:cn(p.out),kind:p.kind,before:p.before,margin:p.margin,notional:p.notional,entry:p.entry,exit:p.exit,fee:p.fee,slip:p.slip,funding:p.funding,raw:p.gross,net:p.net,why:p.why,lock:p.target,goal:p.goal});
  }
  const below=trades.filter(p=>p.why==='UNDER').length;
  ms.sort((a,b)=>a-b);
  const balance=(reb=0)=>r.breach?null:100+r.net+r.fees*reb;
  out.push({k,label,period,lev,model,fee,slip,lag,n:r.n,w:r.w,wr:r.wr,eq:balance(),eq60:balance(.6),eq65:balance(.65),dd:r.dd,low:r.low,streak:r.streak,fees:r.fees,slippage:r.slip,funding:r.funding,tps:r.tps,minTp:r.minTake,below,lock:trades.filter(p=>p.why==='LOCK').length,maxMonth:Math.max(0,...Object.values(counts)),medianMargin:ms.length?(ms[Math.floor(ms.length/2)]+ms[Math.floor((ms.length-1)/2)])/2:null,breach:r.breach?.at});
  if(fee===5&&lag===1)console.log(lev,period,model,r.n,r.w,balance()?.toFixed(2)??'STOP',r.dd.toFixed(2),below);
 }
}
for(const [suffix,rows] of [['stats',out],['orders',orders]]){
 const columns=Object.keys(rows[0]);const s='\ufeff'+[columns.join(','),...rows.map(r=>columns.map(k=>typeof r[k]==='number'?+r[k].toFixed(9):r[k]??'').join(','))].join('\r\n')+'\r\n';
 const f=new URL('checked-'+label+'-'+suffix+'.csv',import.meta.url);
 if(process.argv.includes('--save')&&!fs.existsSync(f))fs.writeFileSync(f,s,{flag:'wx'});
 assert(fs.readFileSync(f,'utf8')===s);
}
console.log('PASS',label,'scenarios',out.length,'closes',orders.length,'controls',checks);
