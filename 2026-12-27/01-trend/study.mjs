import {simulate} from './lab/src/execution.mjs';
import {begin,until,M,Q,H,x,lots,tiers,cn,funds} from './lab/src/inputs.mjs';
import fs from 'node:fs';
import assert from 'node:assert/strict';
const read=p=>fs.readFileSync(p,'utf8').replace(/^\ufeff/,'').trim().split(/\r?\n/).map(r=>r.split(','));
const rows=p=>{const [first,...body]=read(p);return body.map(row=>Object.fromEntries(first.map((k,i)=>[k,row[i]])))};
const outside=process.argv.includes('--outside'),hold=process.argv.includes('--hold');
const latency=process.argv.includes('--latency'),label=(outside?'outside':hold?'hold':'primary')+(latency?'-lat':''),day=24*H;
const dt=s=>Date.parse(s+'T00:00:00+08:00');
const source=hold?'hold':'history';
const prior=rows('ref/'+source+'-orders.csv').filter(z=>z.key.startsWith('price_')&&z.key.includes('_EB_'));
const old=rows('ref/'+source+'-stats.csv');
const stages=outside?[['outside',begin,until]]:hold?[['hold',begin,until]]:[
 ['dev',begin,dt('2026-01-01')],['check',dt('2026-01-01'),dt('2026-12-01')],['recent',dt('2026-12-01'),until],['all',begin,until],['new',dt('2026-12-24')+21*H,until]];
const save=(name,obj)=>{
 const f='out/'+label+'-'+name+'.json',v=JSON.stringify(obj)+'\n';
 if(!fs.existsSync(f)&&process.argv.includes('--save'))fs.writeFileSync(f,v,{flag:'wx'});
 assert(fs.readFileSync(f,'utf8')===v,f);
};
const scenarios=latency?['base','double','stress']:['base','double','strict','stop','stress','lag','fixed'];
const versions=latency?['L','I','W','X']:['EB','C','P','K','PK','S'];
let reproduced=0,matched=0,tp=0;
const book=[],trades=[],daily={},vetoes=[],roll=[];
const near=(a,b)=>assert(Math.abs(a-b)<1e-6,[a,b]);
const sum=a=>a.reduce((s,z)=>s+z.net,0),win=a=>a.filter(z=>z.net>0).length;
function one(g,lo,hi,n,m,slim=false){
 assert(lo>=begin&&hi<=until&&lo<hi&&lo%Q===0&&hi%Q===0);
 const k=['double','stress','fixed'].includes(m)?2:1;
 const cfg={model:'C',turn:true,E:true,B:true,maker:2*k,prior:n!=='EB',net:['P','PK'].includes(n),edge:['K','PK'].includes(n),expire:['W','X'].includes(n),refresh:n==='X',
 S:n==='S',fixed:m==='fixed',extra:['stop','stress'].includes(m),rule:['strict','stress'].includes(m)?'strict':'tick',lag:m==='lag'||latency,ioc:n==='I'};
 const {stat:r,trades:a,dayEq,placed,outOfTape,skipped,vetoes:v}=simulate('L',lo,hi,100,k*5,k*6,1,cfg);
 const id=[g,n,m].join('_');
 assert(!r.breach&&r.minHead>0,id);
 const seen=new Set();
 for(const z of a){
   const key=z.s+'_'+z.signal;assert(!seen.has(key));seen.add(key);
   assert(z.observed<=z.in&&z.signal+M<=z.observed&&z.in>=lo&&z.out<=hi&&z.out>z.in);
   assert(z.margin<=.05*z.before+1e-6&&z.margin>0&&z.d*z.q>0);
   near(z.margin*100,z.notional);near(z.goal,Math.max(4,.8*z.margin));
   near(z.gross-z.fee-z.slip+z.funding,z.net);
   if(z.why==='TP'){assert(z.net>=z.goal);tp++}
   const b=x[z.s],lot=lots[z.s];assert(z.in===z.observed+(cfg.lag?M:0));
   if(cfg.prior){
    near(z.markCheck,b.m.get(z.observed-M)[4]);near(z.tickCheck,b.tick.get(z.observed-M)[4]);
   }
   if(cfg.edge&&z.kind!=='wait')assert(z.d*(z.markCheck-z.edge)>0&&z.d*(z.tickCheck-z.edge)>0&&(!z.passive||z.d*(z.entry-z.edge)>0));
   const t=b.tick.get(z.in);
   if(!z.passive){
    near(z.entry,t[1]*(1+z.d*6*k/10000));
    if(cfg.ioc)assert(z.d*(z.entry-z.tickCheck*(1+z.d*6*k/10000))<1e-8);
   }
   else {
    if(cfg.expire)assert(z.in-z.signal<5*M);
    if(cfg.refresh)assert(z.d*(b.m.get(z.in-M)[4]-b.m.get(z.in-M)[1])>0);
    assert((t[1]-z.entry)*z.d>=lot.tick-1e-7);
    assert(z.d*(z.entry-t[z.d>0?3:2])+1e-8>=Math.max(lot.tick,cfg.rule==='strict'?.0005*z.entry:0));
   }
   if(slim)continue;
   let f=0;
   for(let u=(Math.floor(z.in/(8*H))+1)*8*H;u<=z.out;u+=8*H){
    for(const q of funds.get(u)||[])if(q.s===z.s)f-=z.q*q.rate*q.price;
   }
   near(z.funding,f);
   let fav=0,bad=0,act=0,under=0;
   for(let u=z.in+M;u<z.out;u+=M){
    const price=b.m.get(u)[1],ret=z.d*(price/z.entry-1)*10000;
    fav=Math.max(fav,ret);bad=Math.min(bad,ret);act++;
    if(z.d*(price-z.edge)<=0)under++;
   }
   let off=0;
   if(z.out%M){let e=b.tick.get(z.out+1-M);off=+(z.rawOut<e[3]-1e-8||z.rawOut>e[2]+1e-8)}
   trades.push({id,g,n,m,key,s:z.s,d:z.d,type:z.kind,regime:z.state.regime,paired:+z.state.align,
    er:z.state.er,rv:z.rv,setup:z.setup,signal:z.signal,observed:z.observed,opened:cn(z.in),closed:cn(z.out),in:z.in,out:z.out,
    reason:z.why,eq:z.before,margin:z.margin,N:z.notional,q:z.q,checkMark:z.markCheck,checkTrade:z.tickCheck,edge:z.edge,
    markIn:z.m0,entry:z.entry,exit:z.exit,stop:z.stop,take:z.take,goal:z.goal,shift:z.shiftTime,old:z.oldStop,
    newStop:z.shiftStop,netFloor:z.shiftFloor,fundAt:z.fundAt,rawIn:z.rawIn,rawOut:z.rawOut,openFee:z.entryFee,fee:z.fee,
    slip:z.slip,fund:z.funding,gross:z.gross,net:z.net,netBP:10000*z.net/z.notional,other:z.other,maker:+!!z.passive,
    overlap:+z.reserved,maxFavBP:fav,maxBadBP:bad,under,act,off,held:(z.out-z.in)/M,improved:+!!(z.oldStop&&z.oldStop!==z.shiftStop)});
 }
 if(slim){roll.push({n,m,start:cn(lo),end:cn(hi),net:r.net,low:r.low,dd:r.dd,count:r.n,w:r.w,wr:r.wr,tp:r.tps,held:r.held});return}
 if(n==='EB'&&['dev','check','new','hold'].includes(g)&&['base','double'].includes(m)&&!(g==='new'&&m!=='base')){
  const key='price_'+id,compare=prior.filter(z=>z.key===key),stat=old.find(z=>z.key===key);
  assert(stat&&compare.length===a.length,key);reproduced++;
  near(stat.net,r.net);near(stat.dd,r.dd);
  a.forEach((z,i)=>{const o=compare[i];assert(o.s===z.s&&+o.in===z.in&&+o.out===z.out&&o.reason===z.why);
   for(const k of ['entry','exit','net','fee','slip','q','gross','goal'])near(o[k],z[k]);matched++});
 }
 const move=a.filter(z=>z.why==='MOVE'),loss=a.filter(z=>z.net<0),stops=a.filter(z=>z.why==='SL');
 assert(outOfTape===trades.filter(z=>z.id===id&&z.off).length);
 const cnt=why=>a.filter(z=>z.why===why).length;
 book.push({id,g,n,m,start:cn(lo),end:cn(hi),count:r.n,w:r.w,wr:r.wr,net:r.net,balance:100+r.net,
   low:r.low,dd:r.dd,avg:r.avg,held:r.held,same:r.collisions,gross:r.raw,fee:r.fees,slip:r.slip,fund:r.funding,
   rebate:100+r.reb65,tp:r.tps,met:a.filter(z=>z.net>=z.goal).length,sl:stops.length,slNet:sum(stops),move:move.length,
   mw:win(move),moveNet:sum(move),time:cnt('TIME'),fail:cnt('FAIL'),turn:cnt('TURN'),loss:loss.length,lossNet:sum(loss),
   streak:r.streak,worst:a.length?Math.min(...a.map(z=>z.net)):null,minHead:r.minHead,off:outOfTape,maker:a.filter(z=>z.passive).length,
   veto:v.length,blocked:new Set(v.map(z=>z.s+'_'+z.signal)).size,overlap:r.parallel,skipped,placed:placed.size});
 for(const item of v)vetoes.push({id,...item});
 if(['base','double','stress'].includes(m))daily[id]=dayEq;
}
for(const [g,l,h] of stages){
 for(const n of versions)for(const m of scenarios){
  if((n==='EB'&&m==='lag')||(m==='fixed'&&!['P','PK'].includes(n))||g==='new'&&m!=='base')continue;
  one(g,l,h,n,m);
 }
 console.log('PASS',g,book.filter(z=>z.g===g&&z.m==='base').map(z=>z.n+' '+z.count+' '+z.net.toFixed(3)).join(' / '));
}
for(let t=begin;t+30*day<=until;t+=7*day)for(const n of (latency?versions:['EB','C','P','K','S']))for(const m of ['base','double'])one('rolling',t,t+30*day,n,m,true);
save('stats',book);save('orders',trades);save('days',daily);save('vetoes',vetoes);save('rolling',roll);save('spec',{lots,tiers});
console.log('PASS',label,book.length,'tests',trades.length,'trades',roll.length,'30d',reproduced,'replicas',matched,'ledger matches',tp,'TP incl windows');
