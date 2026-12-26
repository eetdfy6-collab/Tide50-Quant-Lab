import {active,selected,lookup,hold,prefix} from './predict.mjs';
import {M,DAY,begin,until,cn,to,H,save,table} from './lab/case.mjs';
import {simulate} from './lab/src/engine.mjs';
import fs from 'node:fs';
import assert from 'node:assert/strict';
const dt=s=>Date.parse(s+'T00:00:00+08:00');
const test=dt('2026-01-01'),dec=dt('2026-12-01'),seven=dt('2026-12-24')+21*H;
const names=['EB',...active,'EV','ER'],modes=['base','double','late'];
const periods=hold?{hold:[begin,until],clean:[begin,until-100*H]}:{dev:[begin,test],check:[test,dec],recent:[dec,to],gap:[to,seven],new:[seven,until],full:[begin,to],year:[test,until]};
const stats=[],details=[],days={},old=new Map();
const near=(a,b)=>assert(Math.abs(a-b)<1e-6,[a,b]);
if(!hold){
 const a=fs.readFileSync('prior/out/orders.csv','utf8').trim().split(/\r?\n/).map(s=>s.split(','));
 for(const row of a.slice(1)){
  const [g,n,m]=row[0].split('_');if(!['EB','V'].includes(n))continue;
  if(!old.has(row[0]))old.set(row[0],[]);
  old.get(row[0]).push(Object.fromEntries(a[0].map((k,i)=>[k,row[i]])))
 }
}
let match=0,matchRows=0;
const total=(q,k='net')=>q.reduce((n,v)=>n+v[k],0);
function trial(g,l,h,n,m,detailed){
 const key=[g,n,m].join('_'),k=m==='double'?2:1,pick=selected[n==='EV'?'V':n==='ER'?'R':n];
 const {stat:r,trades:a,dayEq,counts,outOfTape}=simulate('L',l,h,100,k*5,k*6,m==='late'?3:1,{model:'C',turn:true,maker:k*2,rule:'tick',E:true,B:true,wave:n!=='EB',solo:active.includes(n),volume:true,pick});
 assert(!r.breach&&r.minHead>0,key);
 const w=a.filter(p=>p.kind==='range'),standard=a.filter(p=>p.kind!=='range');
 assert(!active.includes(n)||!standard.length);
 if(!hold&&detailed&&g!=='year'&&['EB','V'].includes(n)){
  const origin=old.get(key.replace(/^recent_/,'dec_'))||[];assert(origin.length===a.length,[key,origin.length,a.length]);match++;
  a.forEach((p,i)=>{const z=origin[i];assert(p.s===z.s&&p.in===+z.in&&p.out===+z.out&&p.why===z.reason&&p.d===+z.d);near(p.net,z.net);near(p.entry,z.entry);near(p.exit,z.exit);matchRows++})
 }
 if(detailed&&m==='base')days[key]=dayEq;
 for(const p of a){
  const f=p.kind==='range'?lookup.get(p.s+'/'+p.signal):undefined;
  const tag=['EV','V'].includes(n)?'V':n==='ER'?'R':n;
  if(p.kind==='range')assert(f&&f.t>=l&&f.t+M<=p.in&&p.in<f.t+5*M&&f.ratio>=1&&(tag==='V'||f[tag]===1));
  assert(p.in>=l&&p.in<p.out&&p.out<=h&&p.goal>=4&&p.margin<=.05*p.before+1e-7);
  near(p.notional/100,p.margin);near(p.goal,Math.max(4,.8*p.margin));near(p.net,p.gross-p.fee-p.slip+p.funding);
  assert(p.why!=='TP'||p.net>=p.goal);
  if(detailed)details.push({key,s:p.s,d:p.d,type:p.kind,signal:p.signal,opened:cn(p.in),closed:cn(p.out),in:p.in,out:p.out,reason:p.why,equity:p.before,margin:p.margin,N:p.notional,q:p.q,entry:p.entry,exit:p.exit,fee:p.fee,fund:p.funding,net:p.net,goal:p.goal,other:p.other,maker:Number(!!p.passive),reserved:p.reserved,gross:p.gross,slip:p.slip,stop:p.stop,take:p.take,score:f?.score,rank:f?.rank,ratio:f?.ratio})
 }
 const rec={key,g,n,m,start:cn(l),end:cn(h),count:r.n,w:r.w,wr:r.wr,net:r.net,balance:r.net+100,low:r.low,dd:r.dd,avg:r.avg,held:r.held,same:r.collisions,gross:r.raw,fee:r.fees,slip:r.slip,fund:r.funding,reb65:r.net+100+.65*r.fees,range:w.length,rangeNet:total(w),old:standard.length,oldNet:total(standard),tp:r.tps,minTP:r.minTake,sl:a.filter(z=>z.why==='SL').length,streak:r.streak,worst:a.length?Math.min(...a.map(z=>z.net)):null,offTape:outOfTape};
 if(detailed)stats.push(rec);
 return rec;
}
for(const [p,[l,h]] of Object.entries(periods)){
 for(const n of names)for(const m of modes)trial(p,l,h,n,m,true);
 console.log('PASS',p,stats.filter(z=>z.g===p&&z.m==='base').map(z=>z.n+' '+z.count+' '+z.net.toFixed(2)).join(' / '));
}
if(!hold)assert(match===36);console.log('PASS original replay',match,matchRows);
table(prefix+'-stats',stats);table(prefix+'-orders',details);save(prefix+'-days.json',JSON.stringify(days));
if(!hold){
 const months=[],blocks=[];
 for(let t=test;t<dec;){
  const h=t+new Date(Date.UTC(2026,+cn(t).slice(5,7),0)).getUTCDate()*DAY;
  for(const n of names)for(const m of ['base','double'])months.push(trial(cn(t).slice(0,7),t,h,n,m,false));
  t=h;
 }
 for(let t=test;t+30*DAY<=dec;t+=30*DAY)for(const n of names)for(const m of ['base','double'])blocks.push(trial(cn(t).slice(0,10),t,t+30*DAY,n,m,false));
 assert(months.length===220&&blocks.length===220);
 table('months',months);table('blocks',blocks)
}
console.log('PASS replay',prefix,stats.length,'cases',details.length,'trades')
