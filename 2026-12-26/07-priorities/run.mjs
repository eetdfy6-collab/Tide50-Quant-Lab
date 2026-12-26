import assert from 'node:assert/strict';
import fs from 'node:fs';
import {fileURLToPath} from 'node:url';
import {simulate} from './src/engine.mjs';
import {begin,until,cn,group as g,x,M,Q,DAY,lots,H} from './src/inputs.mjs';
process.chdir(fileURLToPath(new URL('.',import.meta.url)));
const save=process.argv.includes('--save');
const write=(f,s)=>{
 const n='out/'+f;
 if(save&&!fs.existsSync(n)){fs.mkdirSync('out',{recursive:true});fs.writeFileSync(n,s,{flag:'wx'})}
 assert(fs.readFileSync(n).equals(Buffer.from(s)),f)
};
function csv(n,a){
 const h=Object.keys(a[0]),round=x=>typeof x==='number'?+x.toFixed(9):x??'';
 write(g+'-'+n+'.csv','\ufeff'+[h.join(','),...a.map(z=>h.map(i=>round(z[i])).join(','))].join('\r\n')+'\r\n');
}
function read(n){const r=fs.readFileSync('archive/out/'+n+'.csv','utf8').trim().split(/\r?\n/).map(v=>v.split(',')),h=r.shift();return r.map(v=>Object.fromEntries(h.map((k,i)=>[k,v[i]])))}
const dev=g==='dev',full=g==='all',stat=[],orders=[],days={},memo=new Map();
const prior=dev?new Map(read('full-stats').map(z=>[z.key,z])):null,prev=dev?read('full-orders').filter(z=>z.key.includes('_C_')):[];
const dt=s=>Date.parse(s+'T00:00:00+08:00');
const cuts=[dt('2025-03-01'),dt('2025-11-01'),dt('2026-06-01'),dt('2026-12-01')];
const m0=['base','double','strict','late','clip','noBTC'];
const primary=['S','E','B','R'],alt=['V','EX','BX','RP'];
const eq=(a,b)=>assert(Math.abs(a-b)<1e-6,JSON.stringify([a,b]));
let checks=0,match=0;
function flags(n){
 const keys=alt.includes(n)?[n]:Array.from(n==='C'?'':n);
 return Object.fromEntries(keys.map(k=>[k,true]))
}
function add(n,p){return n==='C'?p:n+p}
function run(n,mode,l,h){
 const factor=mode==='double'?2:1;
 return simulate('L',l,h,100,5*factor,6*factor,mode==='late'?3:1,{model:'C',turn:true,maker:2*factor,rule:mode==='strict'?'strict':'tick',clip:mode==='clip',withoutShort:mode==='noBTC',...flags(n)})
}
function trial(n,mode='base',period='all',l=begin,h=until){
 const key=[g,period,n,mode].join('_');
 if(memo.has(key))return memo.get(key);
 const {stat:r,trades:a,dayEq,outOfTape}=run(n,mode,l,h),o=flags(n);
 assert(!r.breach&&r.minHead>0&&r.lev===100,JSON.stringify([key,r.breach]));
 if(n==='C'&&dev){
  const id=['full',period,'C',mode].join('_');
  if(prior.has(id)){
   const z=prior.get(id);eq(r.net,z.net);eq(r.w,z.w);eq(r.dd,z.dd);eq(r.low,z.low);checks++;
   const b=prev.filter(j=>j.key===id);assert(b.length===a.length);
   for(const [i,v] of a.entries()){
    const w=b[i];assert(v.s===w.s&&v.d===+w.d&&v.in===+w.in&&v.out===+w.out&&v.why===w.reason);eq(v.entry,w.entry);eq(v.exit,w.exit);eq(v.net,w.net);match++;
   }
  }else assert(period!=='all');
 }
 for(const p of a){
  const {s,d}=p;assert(l<=p.setup&&p.setup<=p.origin&&p.origin<=p.signal&&p.signal+M<=p.in&&p.in<=p.out&&p.out<=h);
  eq(p.notional,p.margin*100);eq(p.goal,Math.max(4,.8*p.margin));assert(p.margin<=p.before*.05+1e-7&&p.before*.05-p.margin<lots[s].step*p.entry/100+1e-6);
  eq(p.net,p.gross-p.fee-p.slip+p.funding);
  if(p.why==='TP'||p.why==='LOCK')assert(p.net>=p.goal);
  if(p.armed)assert((o.R||o.RP)&&p.in<p.armed&&p.armed<=p.out&&p.armNet>=p.goal&&p.lockPeak>=p.armNet);
  if(p.why==='LOCK'||p.why==='UNDER')assert(p.armed&&p.out>p.armed&&p.net<=p.target+1e-7&&(p.why==='LOCK')===(p.net>=p.goal));
  if(p.why==='FAIL'){
   assert(o.S&&['fast','breakout','retest'].includes(p.kind)&&p.out%Q===0&&p.out-2*Q>=p.in&&p.net<=0);
   for(const j of [M,Q+M])assert(d*(x[s].m.get(p.out-j)[4]-p.edge)<0);
   assert(d*(x[s].m.get(p.out)[1]-p.edge)<0)
  }
  if(p.trailRaised)assert(o.V&&p.trailRaised>p.in+2*Q);
  if(d===-1&&s==='ETHUSDT'){
   assert(!o.EX);
   if(o.E)assert(p.state.peerER>=.3&&p.state.peerDir===-1);
  }
  if(s==='BTCUSDT'&&d===-1){
   assert(mode!=='noBTC'&&p.kind==='wait');
   if(o.B){
    const last=x[s].m.get(p.in-M),level=p.ref*1.008;
    assert(p.hitAt&&p.hitAt<p.in&&p.in<p.signal+60*M&&x[s].m.get(p.hitAt-M)[2]>=level);
    assert(last[4]<last[1]&&last[4]<level);
   }
   if(o.BX)assert(p.state.dir<0&&p.state.peerDir<0);
  }
  orders.push({key,s,d,type:p.kind,setup:cn(p.setup),origin:cn(p.origin),signal:cn(p.signal),opened:cn(p.in),closed:cn(p.out),in:p.in,out:p.out,reason:p.why,edge:p.edge,ref:p.ref,regime:p.state.regime,peerER:p.state.peerER,peerDir:p.state.peerDir,dir:p.state.dir,maker:+p.passive,equity:p.before,margin:p.margin,N:p.notional,q:p.q,entry:p.entry,exit:p.exit,stop:p.stop,take:p.take,goal:p.goal,gross:p.gross,fee:p.fee,slip:p.slip,fund:p.funding,net:p.net,hit:p.hitAt||'',raised:p.trailRaised||'',armed:p.armed||'',armNet:p.armNet,peak:p.lockPeak,lock:p.target,backs:p.backs,other:p.other});
 }
 const subset=(cond)=>a.filter(cond),sum=q=>q.reduce((s,v)=>s+v.net,0);
 const eth=subset(p=>p.s==='ETHUSDT'&&p.d<0),btc=subset(p=>p.s==='BTCUSDT'&&p.d<0),loss=subset(p=>p.net<0),win=subset(p=>p.net>0),armed=subset(p=>p.armed);
 const row={key,g,period,n,mode,from:cn(l),to:cn(h),count:r.n,w:r.w,wr:r.wr,net:r.net,end:r.net+100,low:r.low,dd:r.dd,gross:r.raw,fee:r.fees,slip:r.slip,fund:r.funding,reb60:100+r.net+.6*r.fees,reb65:100+r.net+.65*r.fees,avg:r.avg,held:r.held,winAvg:win.length?sum(win)/win.length:null,lossAvg:loss.length?sum(loss)/loss.length:null,largestLoss:Math.min(0,...a.map(p=>p.net)),streak:r.streak,same:r.collisions,tp:r.tps,minTP:r.minTake,ethN:eth.length,eth:sum(eth),btcN:btc.length,btc:sum(btc),fails:subset(p=>p.why==='FAIL').length,raised:subset(p=>p.trailRaised).length,armed:armed.length,locks:subset(p=>p.why==='LOCK').length,under:subset(p=>p.why==='UNDER').length,below:subset(p=>p.armed&&p.net<p.goal).length,rawTrailDiff:sum(armed)-armed.reduce((s,p)=>s+p.armNet,0),beyond:outOfTape,head:r.minHead};
 if(period==='all')days[key]=dayEq;
 stat.push(row);memo.set(key,row);
 return row;
}
function score(n){
 const z=trial(n),double=trial(n,'double'),cut=trial(n,'base','complete',begin,cuts[3]);
 const parts=[0,1,2].map(i=>trial(n,'base','part'+(i+1),cuts[i],cuts[i+1]).net);
 return {n,base:z.end,dd:z.dd,doubled:double.end,complete:cut.end,parts};
}
const saveRows=()=>{csv('stats',stat);csv('orders',orders);write(g+'-daily.json',JSON.stringify(days)+'\n')};
let decision;
if(dev){
 let chosen='C',stack='C';
 const plan=[],all=new Set(['C']);score('C');
 for(let i=0;i<4;i++){
  const p=primary[i],test=add(chosen,p),priorScore=score(chosen);
  stack=add(stack,p);
  for(const k of [p,test,alt[i],stack]){all.add(k);score(k)}
  const a=score(test),b=priorScore;
  const nGain=a.parts.filter((v,j)=>v>b.parts[j]+1e-7).length;
  const conditions=[a.base>b.base+1e-7,a.dd<=b.dd+1e-7,a.doubled>=b.doubled-1e-7,a.complete>=b.complete-1e-7,nGain>=2];
  const pass=conditions.every(Boolean);
  plan.push({step:i+1,primary:p,alt:alt[i],prev:chosen,base:b,test,score:a,stack,nGain,conditions,pass,keep:pass?test:chosen});
  if(pass)chosen=test;
  console.log('PASS step',i+1,JSON.stringify(plan.at(-1)));
  write('step'+(i+1)+'.json',JSON.stringify(plan.at(-1),null,2)+'\n');
 }
 decision={chosen,plan,variants:[...all]};
 write('decision.json',JSON.stringify(decision,null,2)+'\n');
}else decision=JSON.parse(fs.readFileSync('out/decision.json','utf8'));
for(const n of decision.variants){
 for(const m of m0)trial(n,m);
 if(full)trial(n,'base','complete',begin,cuts[3]);
 const r=trial(n);console.log(g,n,r.count,r.w,r.end.toFixed(2),r.dd.toFixed(2),trial(n,'double').end.toFixed(2),r.fails,r.armed,r.under)
}
if(full||dev)for(let l=begin;l<until;){
 const h=l+new Date(Date.UTC(+cn(l).slice(0,4),+cn(l).slice(5,7),0)).getUTCDate()*DAY;
 if(h<=until)for(const n of dev?['C']:decision.variants)for(const mode of ['base','double'])trial(n,mode,cn(l).slice(0,7),l,h);
 l=h;
}
if(dev)assert(checks===48);
saveRows();console.log('PASS CORE',g,stat.length,orders.length,checks,match);
if(full&&!process.argv.includes('--core')){
 const windows=[];
 for(const n of new Set(['C',decision.chosen,...primary,'SEBR'])){
  for(const mode of ['base','double'])for(let l=begin;l+30*DAY<=until;l+=DAY){
   const {stat:r}=run(n,mode,l,l+30*DAY);
   assert(!r.breach&&r.minHead>0);
   windows.push({n,mode,from:cn(l),to:cn(l+30*DAY),count:r.n,w:r.w,net:r.net,low:r.low,dd:r.dd})
  }
  console.log('PASS 30D',n,windows.length);
 }
 csv('windows',windows)
}
