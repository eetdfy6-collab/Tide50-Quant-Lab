import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import {createHash} from 'node:crypto';
import {simulate} from './engine.mjs';
import {begin,until,to,DAY,date,cn,home,test,lots,march} from './inputs.mjs';
import {variants,counts} from './signals.mjs';
const digest=b=>createHash('sha256').update(b).digest('hex');
const wantLev=+process.argv.find(t=>['30','100'].includes(t));
assert([30,100].includes(wantLev),'choose 30 or 100');
const second=process.argv.includes('--stage2');
const prefix=(march?'march':test?'april':'hist')+wantLev+(second?'-v2':'');
const fmt=v=>typeof v==='number'?Number(v.toFixed(9)):v??'';
const store=(file,b)=>{
 const f=path.join(home,prefix+'-'+file);
 if(process.argv.includes('--save')&&!fs.existsSync(f))fs.writeFileSync(f,b,{flag:'wx'});
 assert.equal(digest(fs.readFileSync(f)),digest(b));
};
const csv=rows=>{const hdr=Object.keys(rows[0]);return '\ufeff'+[hdr.join(','),...rows.map(z=>hdr.map(k=>fmt(z[k])).join(','))].join('\r\n')+'\r\n'};
const old=fs.readFileSync(path.join(home,'core/leverage.csv'),'utf8').trim().split(/\r?\n/).slice(1).map(t=>t.split(','));
const oldFills=fs.readFileSync(path.join(home,'core/fills.csv'),'utf8').trim().split(/\r?\n/).slice(1).map(t=>t.split(','));
const mo=m=>String(m).padStart(2,'0');
const periods=test?[['holdout',begin,until]]:[['full',begin,until],['six',begin,date('12-01')],['early',begin,date('10-01')],['later',date('10-01'),until],...Array.from({length:6},(_,i)=>[mo(6+i),date(mo(6+i)+'-01'),date(mo(7+i)+'-01')]),['12',date('12-01'),until]];
let controls=0,matched=0;
const sums=[],details=[],daily={};
function same(a,b,eps=1e-5){assert(Math.abs(a-b)<eps,[a,b].join(' / '))}
for(const [period,lo,hi] of periods)for(const [fee,slip,lag] of [[5,6,1],[10,12,1],[5,6,3],[6,6,1],[6,12,1]])for(const k of variants){
 const lev=wantLev;
 const {stat:a,trades,dayEq}=simulate(k,lo,hi,lev,fee,slip,lag);
 const key=[lev,period,k,fee,slip,lag].join('_');
 if(!test&&k==='A'&&!['early','later'].includes(period)){
  function match(v){return +v[0]===lev&&v[1]===period&&v[2]==='equity'&&+v[3]===fee&&+v[4]===slip&&+v[5]===lag}
  const c=old.find(match);assert(c&&+c[9]===a.n&&+c[10]===a.w);
  same(a.net+100,+c[12]);same(a.dd*1,+c[15]);controls++;
  const orig=oldFills.filter(match);
  assert.equal(orig.length,a.n);
  trades.forEach((p,j)=>{
   const v=orig[j];assert(p.s===v[7]&&cn(p.in)===v[10]&&cn(p.out)===v[11]&&p.why===v[21]);
   same(p.net,+v[20]);matched++;
  });
 }
 const months={},days={};let tp=0;
 for(const p of trades){
  const t=cn(p.in),dt=cn(p.out).slice(0,10);months[t.slice(0,7)]=(months[t.slice(0,7)]||0)+1;
  days[dt]=(days[dt]||0)+p.net;
  assert(p.out>p.in&&p.in>p.signal&&p.signal>=p.setup&&p.margin<=.05*p.before+1e-7);
  assert(.05*p.before-p.margin<lots[p.s].step*p.entry/lev+1e-6);
  same(p.margin*lev,p.N??p.notional);same(p.net,p.gross-p.fee-p.slip+p.funding);
  if(p.why==='TP'){assert(p.net>=4&&p.net>=p.margin*.80);tp++}
  if(p.why==='FAIL')assert('CDE'.includes(k)&&p.net<=0&&p.out>=p.in+1800000);
  details.push({key,setup:cn(p.setup),signal:cn(p.signal),asset:p.s,side:p.d,type:p.kind,entryTime:t,exitTime:cn(p.out),entry:p.entry,exit:p.exit,edge:p.edge,equityBefore:p.before,notional:p.notional,margin:p.margin,goal:p.goal,qty:p.q,net:p.net,gross:p.gross,fees:p.fee,slip:p.slip,funding:p.funding,why:p.why,other:p.other});
 }
 assert.equal(tp,a.tps);
 const end=r=>a.breach?null:100+a.net+r*a.fees;
 const row={key,lev,period,id:k,fee,slip,lag,start:a.lo,until:a.hi,n:a.n,w:a.w,wr:a.wr,net:a.net,balance:end(0),balance60:end(.6),balance65:end(.65),dd:a.dd,low:a.low,fees:a.fees,slippage:a.slip,fund:a.funding,raw:a.raw,stop:a.breach?.at,streak:a.streak,tp,minTP:a.minTake,skips:a.guards,fails:a.invalidated,minHead:a.minHead,minutesBoth:a.parallel,daysBestRemoved:a.bestDayRemoved,avg:a.avg,maxMonth:Math.max(0,...Object.values(months)),exposure:a.held,signalCount:a.due};
 sums.push(row);daily[key]=dayEq;
 if(fee===5&&slip===6&&lag===1&&['full','six','holdout'].includes(period))console.log(period,lev,k,a.n,a.w,a.net?.toFixed(2)??'cut',a.dd.toFixed(2),a.guards,a.invalidated);
}
assert.equal(controls,test||second?0:45);
store('stats.csv',csv(sums));store('trades.csv',csv(details));store('days.json',JSON.stringify(daily)+'\n');
console.log('PASS',prefix,sums.length,details.length,'control runs',controls,'matched trades',matched);
