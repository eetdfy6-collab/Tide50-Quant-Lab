import {M,H,DAY,begin,until,cn,to,names,config,run,save,table} from './case.mjs';
import assert from 'node:assert/strict';
import fs from 'node:fs';
const dt=s=>Date.parse(s+'T00:00:00+08:00'),jan=dt('2026-01-01'),dec=dt('2026-12-01'),fresh=dt('2026-12-24')+21*H;
const windows={full:[begin,to],dev:[begin,jan],check:[jan,dec],dec:[dec,to],gap:[to,fresh],new:[fresh,until],extend:[begin,until]};
const detail=[],stats=[],days={},months=[],slices=[],filters=[],counts={};
const prev=fs.readFileSync('base/out/all-orders.csv','utf8').trim().split(/\r?\n/).map(z=>z.split(','));
const close=(a,b,eps=1e-6)=>assert(Math.abs(a-b)<eps,[a,b]);
const total=a=>a.reduce((v,t)=>v+t.net,0);
function trial(period,l,h,n,m,main){
 const key=[period,n,m].join('_');
 const {stat:r,trades:a,dayEq,counts,placed,outOfTape}=run(n,m,l,h);
 assert(!r.breach&&r.minHead>0,JSON.stringify({key,breach:r.breach}));
 const w=a.filter(p=>p.kind==='range'),old=a.filter(p=>p.kind!=='range');
 const row={key,period,n,m,start:cn(l),stop:cn(h),count:a.length,w:r.w,wr:r.wr,end:r.net+100,net:r.net,low:r.low,dd:r.dd,avg:r.avg,held:r.held,raw:r.raw,fee:r.fees,slip:r.slip,fund:r.funding,reb60:100+r.net+.6*r.fees,reb65:100+r.net+.65*r.fees,same:r.collisions,streak:r.streak,range:w.length,rangeWin:w.filter(t=>t.net>0).length,rangeNet:total(w),oldN:old.length,oldNet:total(old),worst:Math.min(0,...a.map(x=>x.net)),tp:r.tps,minTP:r.minTake,maker:a.filter(x=>x.passive).length,quotes:placed.size,offTape:outOfTape};
 for(const p of a){
  assert(p.signal+M<=p.in&&p.out>p.in&&p.in>=l&&p.out<=h&&p.setup>=l);
  close(p.margin*100,p.notional);close(p.goal,Math.max(4,.8*p.margin));
  close(p.net,p.gross-p.slip-p.fee+p.funding);
  assert(p.why!=='TP'||p.net>=p.goal);
  if(p.kind==='range')assert(p.in-p.signal<5*M&&p.expected>=p.goal-1e-7&&p.d*(p.take-p.entry)>=2*p.d*(p.entry-p.stop)-1e-7);
 }
 if(main){
  stats.push(row);
  if(period==='full'&&m==='base')days[n]=dayEq;
  filters.push({key,...Object.fromEntries(['opened','turn','price','goal','friction','room','stop','busy','queue'].map(k=>[k,counts[k]||0]))});
  if(period==='full'&&n==='EB'){
   const v=prev.filter(t=>t[0]==='all_all_EB_'+m);
   assert(a.length===v.length);
   for(let j=0;j<a.length;j++){
    const z=Object.fromEntries(prev[0].map((k,i)=>[k,v[j][i]])),p=a[j];
    assert(z.s===p.s&&+z.in===p.in&&+z.out===p.out&&z.reason===p.why);close(z.net,p.net);close(z.entry,p.entry);close(z.exit,p.exit)
   }
   console.log('MATCH',key,v.length)
  }
  for(const p of a)detail.push({key,s:p.s,d:p.d,type:p.kind,signal:p.signal,opened:cn(p.in),closed:cn(p.out),in:p.in,out:p.out,reason:p.why,equity:p.before,margin:p.margin,N:p.notional,q:p.q,entry:p.entry,exit:p.exit,fee:p.fee,fund:p.funding,net:p.net,goal:p.goal,other:p.other,maker:Number(Boolean(p.passive)),reserved:p.reserved,gross:p.gross,slip:p.slip,stop:p.stop,take:p.take,edge:p.edge,er:p.er,rv:p.volratio,tag:p.tag,expected:p.expected,best:p.best,deep:p.deep,entryFee:p.entryFee,rawIn:p.rawIn,rawOut:p.rawOut});
 }
 return row
}
for(const [period,[l,h]] of Object.entries(windows)){
 for(const n of names)for(const m of period==='extend'?['base']:config)trial(period,l,h,n,m,true);
 console.log('PASS',period,stats.length,detail.length)
}
table('orders',detail);table('stats',stats);table('filters',filters);save('daily.json',JSON.stringify(days));
for(let l=begin;l<dec;){
 const h=l+new Date(Date.UTC(+cn(l).slice(0,4),+cn(l).slice(5,7),0)).getUTCDate()*DAY;
 for(const n of names)for(const m of ['base','double'])months.push(trial(cn(l).slice(0,7),l,h,n,m,false));
 l=h;
}
table('monthly',months);
for(const n of names)for(const m of ['base','double'])for(let l=begin;l+90*DAY<=to;l+=90*DAY)slices.push(trial(cn(l).slice(0,10),l,l+90*DAY,n,m,false));
table('quarter',slices);
console.log('PASS CORE',stats.length,detail.length,months.length,slices.length);
